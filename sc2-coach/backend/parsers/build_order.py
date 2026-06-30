from __future__ import annotations

from typing import Any, Optional

from backend.models.schemas import BuildOrderEvent


def _game_seconds(frame: int, replay: Any) -> float:
    if hasattr(replay, "game_fps") and replay.game_fps:
        return frame / replay.game_fps
    return frame / 16.0


def extract_build_order(
    replay: Any,
    player: Any,
    spawningtool_data: Optional[dict[str, Any]] = None,
    max_supply: int = 64,
) -> list[BuildOrderEvent]:
    events: list[BuildOrderEvent] = []

    if spawningtool_data:
        events.extend(_from_spawningtool(spawningtool_data, player))
        if events:
            return events[: max_supply * 2]

    events.extend(_from_sc2reader(replay, player))
    return events


def _from_spawningtool(data: dict[str, Any], player: Any) -> list[BuildOrderEvent]:
    events: list[BuildOrderEvent] = []
    player_name = player.name if hasattr(player, "name") else player.get("name", "")

    players_data = data.get("players", {})
    if isinstance(players_data, dict):
        pdata = players_data.get(player_name, {})
        for entry in pdata.get("units", []):
            events.append(
                BuildOrderEvent(
                    time=float(entry.get("time", 0)),
                    name=str(entry.get("name", entry.get("unit", "Unknown"))),
                    supply=int(entry.get("supply", 0)),
                    event_type=str(entry.get("type", "unit")),
                )
            )

    events.sort(key=lambda e: e.time)
    return events


def _from_sc2reader(replay: Any, player: Any) -> list[BuildOrderEvent]:
    events: list[BuildOrderEvent] = []
    pid = getattr(player, "pid", None)

    for event in getattr(replay, "events", []):
        if getattr(event, "player", None) and getattr(event.player, "pid", None) != pid:
            continue

        name = None
        event_type = "action"

        if hasattr(event, "ability") and event.ability:
            name = getattr(event.ability, "name", None) or str(event.ability)
            event_type = "ability"
        elif hasattr(event, "unit") and event.unit:
            name = getattr(event.unit, "name", None) or str(event.unit)
            event_type = "unit"
        elif hasattr(event, "name"):
            name = event.name

        if not name:
            continue

        frame = getattr(event, "frame", 0)
        supply = getattr(event, "supply", 0) or 0
        events.append(
            BuildOrderEvent(
                time=_game_seconds(frame, replay),
                name=name,
                supply=int(supply),
                event_type=event_type,
            )
        )

    events.sort(key=lambda e: e.time)
    return events[:128]

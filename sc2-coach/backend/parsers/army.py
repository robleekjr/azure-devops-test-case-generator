from __future__ import annotations

from typing import Any

from backend.models.schemas import ArmyMetrics, TimeSeriesPoint

ARMY_UNIT_TYPES = {"Unit", "HeroicUnit"}


def _game_seconds(frame: int, replay: Any) -> float:
    if hasattr(replay, "game_fps") and replay.game_fps:
        return frame / replay.game_fps
    return frame / 16.0


def extract_army(replay: Any, player: Any) -> ArmyMetrics:
    metrics = ArmyMetrics()
    pid = getattr(player, "pid", None)
    supply_points: list[TimeSeriesPoint] = []
    army_value_points: list[TimeSeriesPoint] = []

    for event in getattr(replay, "events", []):
        if event.__class__.__name__ != "PlayerStatsEvent":
            continue
        if getattr(event, "pid", None) != pid:
            continue

        t = _game_seconds(getattr(event, "frame", 0), replay)
        food_army = float(getattr(event, "food_army", 0))
        supply_points.append(TimeSeriesPoint(time=t, value=food_army))
        army_value_points.append(
            TimeSeriesPoint(
                time=t,
                value=float(getattr(event, "minerals_used_current_army", 0))
                + float(getattr(event, "vespene_used_current_army", 0)),
            )
        )

    metrics.supply_over_time = supply_points
    metrics.army_value_over_time = army_value_points
    metrics.composition_at_key_times = _composition_at_times(replay, player, [300, 480, 720])
    return metrics


def _composition_at_times(
    replay: Any,
    player: Any,
    key_times: list[int],
) -> dict[str, dict[str, int]]:
    pid = getattr(player, "pid", None)
    composition: dict[str, dict[str, int]] = {}

    for target_time in key_times:
        label = f"{target_time // 60}min"
        units: dict[str, int] = {}

        for unit in getattr(replay, "objects", {}).values() if hasattr(replay, "objects") else []:
            if getattr(unit, "owner", None) and getattr(unit.owner, "pid", None) != pid:
                continue
            if getattr(unit, "is_building", False):
                continue
            if getattr(unit, "died_at", None) and unit.died_at / (replay.game_fps or 16) < target_time:
                continue
            born_at = getattr(unit, "born_at", 0)
            if born_at and born_at / (replay.game_fps or 16) > target_time:
                continue

            name = getattr(unit, "name", "Unknown")
            unit_type = getattr(unit, "unit_type", "")
            if unit_type and unit_type not in ARMY_UNIT_TYPES and "Unit" not in str(unit_type):
                continue
            units[name] = units.get(name, 0) + 1

        if units:
            composition[label] = units

    return composition

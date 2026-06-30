from __future__ import annotations

from collections import defaultdict
from typing import Any

from backend.models.schemas import Engagement

UNIT_COSTS = {
    "Marine": 50,
    "Marauder": 100,
    "SiegeTank": 150,
    "Medivac": 100,
    "Hellion": 100,
    "Banshee": 150,
    "Battlecruiser": 400,
    "Zealot": 100,
    "Stalker": 125,
    "Immortal": 275,
    "Colossus": 300,
    "Phoenix": 150,
    "VoidRay": 250,
    "Zergling": 25,
    "Roach": 75,
    "Hydralisk": 100,
    "Mutalisk": 100,
    "Ultralisk": 300,
    "Queen": 150,
}


def _game_seconds(frame: int, replay: Any) -> float:
    if hasattr(replay, "game_fps") and replay.game_fps:
        return frame / replay.game_fps
    return frame / 16.0


def extract_engagements(replay: Any, player: Any, window_seconds: float = 5.0) -> list[Engagement]:
    pid = getattr(player, "pid", None)
    deaths: list[tuple[float, str, tuple[float, float] | None]] = []

    for event in getattr(replay, "events", []):
        if event.__class__.__name__ != "UnitDiedEvent":
            continue
        unit = getattr(event, "unit", None)
        if not unit:
            continue
        owner = getattr(unit, "owner", None)
        if not owner or getattr(owner, "pid", None) != pid:
            continue
        if getattr(unit, "is_building", False) or getattr(unit, "is_worker", False):
            continue

        pos = None
        if hasattr(unit, "location") and unit.location:
            pos = (float(unit.location.x), float(unit.location.y))

        deaths.append(
            (
                _game_seconds(getattr(event, "frame", 0), replay),
                getattr(unit, "name", "Unknown"),
                pos,
            )
        )

    if not deaths:
        return []

    deaths.sort(key=lambda d: d[0])
    clusters: list[list[tuple[float, str, tuple[float, float] | None]]] = []
    current = [deaths[0]]

    for death in deaths[1:]:
        if death[0] - current[-1][0] <= window_seconds:
            current.append(death)
        else:
            if len(current) >= 3:
                clusters.append(current)
            current = [death]

    if len(current) >= 3:
        clusters.append(current)

    engagements: list[Engagement] = []
    for cluster in clusters:
        units_lost: dict[str, int] = defaultdict(int)
        minerals_lost = 0.0
        for _, name, _ in cluster:
            units_lost[name] += 1
            minerals_lost += UNIT_COSTS.get(name, 75)

        avg_time = sum(d[0] for d in cluster) / len(cluster)
        location = cluster[0][2]
        outcome = "heavy_loss" if len(cluster) >= 8 else "moderate_loss"

        engagements.append(
            Engagement(
                time=avg_time,
                location=location,
                units_lost=dict(units_lost),
                minerals_lost=minerals_lost,
                outcome=outcome,
            )
        )

    return engagements

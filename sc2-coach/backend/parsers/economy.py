from __future__ import annotations

from typing import Any

from backend.models.schemas import (
    EconomyMetrics,
    ExpansionTiming,
    SupplyBlock,
    TimeSeriesPoint,
)

EXPANSION_BUILDINGS = {
    "Hatchery",
    "Nexus",
    "CommandCenter",
    "OrbitalCommand",
    "PlanetaryFortress",
}


def _game_seconds(frame: int, replay: Any) -> float:
    if hasattr(replay, "game_fps") and replay.game_fps:
        return frame / replay.game_fps
    return frame / 16.0


def _bucket_stats(points: list[TimeSeriesPoint], early_end: float = 240, mid_end: float = 480) -> tuple[dict, dict, dict]:
    def avg_in_range(start: float, end: float) -> dict[str, float]:
        subset = [p for p in points if start <= p.time < end]
        if not subset:
            return {}
        return {"avg": sum(p.value for p in subset) / len(subset)}

    early = avg_in_range(0, early_end)
    mid = avg_in_range(early_end, mid_end)
    late = avg_in_range(mid_end, float("inf"))
    return early, mid, late


def extract_economy(replay: Any, player: Any) -> EconomyMetrics:
    metrics = EconomyMetrics()
    pid = getattr(player, "pid", None)

    workers: list[TimeSeriesPoint] = []
    mineral_rate: list[TimeSeriesPoint] = []
    vespene_rate: list[TimeSeriesPoint] = []
    unspent_minerals: list[TimeSeriesPoint] = []
    unspent_vespene: list[TimeSeriesPoint] = []
    supply_used: list[TimeSeriesPoint] = []
    supply_cap: list[TimeSeriesPoint] = []

    for event in getattr(replay, "events", []):
        if event.__class__.__name__ != "PlayerStatsEvent":
            continue
        if getattr(event, "pid", None) != pid:
            continue

        t = _game_seconds(getattr(event, "frame", 0), replay)
        workers.append(TimeSeriesPoint(time=t, value=float(getattr(event, "food_used", 0))))
        mineral_rate.append(TimeSeriesPoint(time=t, value=float(getattr(event, "minerals_collection_rate", 0))))
        vespene_rate.append(TimeSeriesPoint(time=t, value=float(getattr(event, "vespene_collection_rate", 0))))
        unspent_minerals.append(TimeSeriesPoint(time=t, value=float(getattr(event, "minerals_current", 0))))
        unspent_vespene.append(TimeSeriesPoint(time=t, value=float(getattr(event, "vespene_current", 0))))
        supply_used.append(TimeSeriesPoint(time=t, value=float(getattr(event, "food_used", 0))))
        supply_cap.append(TimeSeriesPoint(time=t, value=float(getattr(event, "food_made", 0))))

    metrics.workers_over_time = workers
    metrics.minerals_collected_rate = mineral_rate
    metrics.vespene_collected_rate = vespene_rate
    metrics.unspent_minerals = unspent_minerals
    metrics.unspent_vespene = unspent_vespene
    metrics.supply_used = supply_used
    metrics.supply_cap = supply_cap
    metrics.supply_blocks = _detect_supply_blocks(supply_used, supply_cap)
    metrics.expansions = _detect_expansions(replay, player)

    early, mid, late = _bucket_stats(unspent_minerals)
    metrics.early_game = {"avg_unspent_minerals": early.get("avg", 0)}
    metrics.mid_game = {"avg_unspent_minerals": mid.get("avg", 0)}
    metrics.late_game = {"avg_unspent_minerals": late.get("avg", 0)}

    return metrics


def _detect_supply_blocks(
    supply_used: list[TimeSeriesPoint],
    supply_cap: list[TimeSeriesPoint],
    threshold_seconds: float = 3.0,
) -> list[SupplyBlock]:
    blocks: list[SupplyBlock] = []
    if not supply_used or not supply_cap:
        return blocks

    cap_by_time = {int(p.time): p.value for p in supply_cap}
    block_start: float | None = None
    block_cap = 0
    block_used = 0

    for point in supply_used:
        cap = cap_by_time.get(int(point.time), point.value)
        at_cap = cap > 0 and point.value >= cap

        if at_cap and block_start is None:
            block_start = point.time
            block_cap = int(cap)
            block_used = int(point.value)
        elif not at_cap and block_start is not None:
            duration = point.time - block_start
            if duration >= threshold_seconds:
                blocks.append(
                    SupplyBlock(
                        time=block_start,
                        duration_seconds=duration,
                        supply_used=block_used,
                        supply_cap=block_cap,
                    )
                )
            block_start = None

    return blocks


def _detect_expansions(replay: Any, player: Any) -> list[ExpansionTiming]:
    expansions: list[ExpansionTiming] = []
    pid = getattr(player, "pid", None)
    base_count = 0

    for event in getattr(replay, "events", []):
        if event.__class__.__name__ not in ("UnitBornEvent", "UnitDoneEvent"):
            continue
        unit = getattr(event, "unit", None)
        if not unit:
            continue
        owner = getattr(unit, "owner", None)
        if owner and getattr(owner, "pid", None) != pid:
            continue

        unit_name = getattr(unit, "name", "") or ""
        if unit_name not in EXPANSION_BUILDINGS:
            continue

        base_count += 1
        if base_count <= 1:
            continue

        expansions.append(
            ExpansionTiming(
                base_number=base_count,
                time=_game_seconds(getattr(event, "frame", 0), replay),
                building=unit_name,
            )
        )

    return expansions

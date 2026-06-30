from __future__ import annotations

from typing import Any

from backend.models.schemas import APMMetrics


def extract_apm(replay: Any, player: Any) -> APMMetrics:
    metrics = APMMetrics()

    if hasattr(player, "apm"):
        metrics.overall_apm = float(getattr(player, "apm", 0) or 0)
    if hasattr(player, "epm"):
        metrics.overall_epm = float(getattr(player, "epm", 0) or 0)

    apm_by_minute: dict[int, float] = {}
    epm_by_minute: dict[int, float] = {}

    if hasattr(player, "stats") and isinstance(player.stats, dict):
        for minute, stats in player.stats.items():
            try:
                minute_int = int(minute)
            except (TypeError, ValueError):
                continue
            if isinstance(stats, dict):
                apm_by_minute[minute_int] = float(stats.get("apm", 0) or 0)
                epm_by_minute[minute_int] = float(stats.get("effective_apm", stats.get("epm", 0)) or 0)

    if not apm_by_minute and hasattr(replay, "apm"):
        replay_apm = getattr(replay, "apm", {})
        player_name = getattr(player, "name", "")
        pdata = replay_apm.get(player_name, {}) if isinstance(replay_apm, dict) else {}
        for minute, value in pdata.items():
            try:
                apm_by_minute[int(minute)] = float(value)
            except (TypeError, ValueError):
                continue

    metrics.apm_by_minute = apm_by_minute
    metrics.epm_by_minute = epm_by_minute

    if not metrics.overall_apm and apm_by_minute:
        metrics.overall_apm = sum(apm_by_minute.values()) / len(apm_by_minute)
    if not metrics.overall_epm and epm_by_minute:
        metrics.overall_epm = sum(epm_by_minute.values()) / len(epm_by_minute)

    return metrics

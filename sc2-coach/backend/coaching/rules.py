from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.config import settings
from backend.models.schemas import ReplayAnalysis, RuleFinding, Severity


def _load_timings() -> dict[str, Any]:
    path = settings.benchmarks_dir / "timings.json"
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _matchup_key(player_race: str, opponent_race: str) -> str:
    race_letter = {"Terran": "T", "Zerg": "Z", "Protoss": "P"}
    p = race_letter.get(player_race, "X")
    o = race_letter.get(opponent_race or "X", "X")
    return f"{p}v{o}"


def _format_time(seconds: float) -> str:
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def evaluate_rules(analysis: ReplayAnalysis) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    timings = _load_timings()
    race = analysis.player.race
    opponent_race = analysis.opponent.race if analysis.opponent else "Unknown"
    matchup = _matchup_key(race, opponent_race)

    findings.extend(_check_supply_blocks(analysis, timings))
    findings.extend(_check_banking(analysis, timings))
    findings.extend(_check_expansions(analysis, timings, race, matchup))
    findings.extend(_check_apm(analysis, timings))
    findings.extend(_check_engagements(analysis))
    findings.extend(_check_build_deviation(analysis))

    return findings


def _check_supply_blocks(analysis: ReplayAnalysis, timings: dict) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    max_acceptable = timings["supply_block"]["max_acceptable_per_game"]
    blocks = analysis.economy.supply_blocks

    if len(blocks) > max_acceptable:
        findings.append(
            RuleFinding(
                severity=Severity.WARNING,
                category="supply",
                message=f"You were supply blocked {len(blocks)} times — aim for {max_acceptable} or fewer.",
                evidence={"count": len(blocks), "blocks": [b.model_dump() for b in blocks[:5]]},
            )
        )

    for block in blocks[:3]:
        findings.append(
            RuleFinding(
                severity=Severity.CRITICAL if block.duration_seconds >= 5 else Severity.WARNING,
                category="supply",
                time=block.time,
                message=(
                    f"Supply block at {_format_time(block.time)} for "
                    f"{block.duration_seconds:.0f}s at {block.supply_used}/{block.supply_cap}."
                ),
                evidence=block.model_dump(),
            )
        )

    return findings


def _check_banking(analysis: ReplayAnalysis, timings: dict) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    warning = timings["banking_thresholds"]["minerals_warning"]
    critical = timings["banking_thresholds"]["minerals_critical"]
    duration_needed = timings["banking_thresholds"]["duration_seconds"]

    streak_start: float | None = None
    streak_max = 0.0

    for point in analysis.economy.unspent_minerals:
        if point.value >= warning and point.time >= 240:
            if streak_start is None:
                streak_start = point.time
            streak_max = max(streak_max, point.value)
        elif streak_start is not None:
            duration = point.time - streak_start
            if duration >= duration_needed:
                severity = Severity.CRITICAL if streak_max >= critical else Severity.WARNING
                findings.append(
                    RuleFinding(
                        severity=severity,
                        category="economy",
                        time=streak_start,
                        message=(
                            f"Banked up to {streak_max:.0f} minerals from "
                            f"{_format_time(streak_start)} for {duration:.0f}s — add production or expand."
                        ),
                        evidence={"max_minerals": streak_max, "duration": duration},
                    )
                )
            streak_start = None
            streak_max = 0.0

    return findings


def _check_expansions(
    analysis: ReplayAnalysis,
    timings: dict,
    race: str,
    matchup: str,
) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    race_timings = timings["expansion_timings"].get(race, {})
    adjustment = timings["matchup_adjustments"].get(matchup, {}).get("third", 0)
    third_target = race_timings.get("third", 330) + adjustment

    expansions = {e.base_number: e for e in analysis.economy.expansions}
    third = expansions.get(3)

    if third and third.time > third_target + 45:
        delay = third.time - third_target
        findings.append(
            RuleFinding(
                severity=Severity.WARNING,
                category="macro",
                time=third.time,
                message=(
                    f"3rd base at {_format_time(third.time)} is ~{delay:.0f}s late "
                    f"for {matchup} (target ~{_format_time(third_target)})."
                ),
                evidence={"actual": third.time, "target": third_target, "building": third.building},
            )
        )
    elif not third and analysis.meta.duration_seconds > third_target + 60:
        findings.append(
            RuleFinding(
                severity=Severity.CRITICAL,
                category="macro",
                time=third_target,
                message=f"No 3rd base detected by {_format_time(third_target)} — prioritize expansion.",
                evidence={"target": third_target},
            )
        )

    return findings


def _check_apm(analysis: ReplayAnalysis, timings: dict) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    low_apm = timings["apm_thresholds"]["low_apm"]
    drop_pct = timings["apm_thresholds"]["midgame_drop_percent"]

    if analysis.apm.overall_apm and analysis.apm.overall_apm < low_apm:
        findings.append(
            RuleFinding(
                severity=Severity.INFO,
                category="mechanics",
                message=f"Overall APM is {analysis.apm.overall_apm:.0f} — practice multitasking drills.",
                evidence={"apm": analysis.apm.overall_apm},
            )
        )

    by_minute = analysis.apm.apm_by_minute
    if len(by_minute) >= 4:
        early = sum(by_minute.get(m, 0) for m in range(1, 4)) / 3
        mid = sum(by_minute.get(m, 0) for m in range(4, 8)) / max(1, len([m for m in range(4, 8) if m in by_minute]))
        if early > 0 and mid < early * (1 - drop_pct / 100):
            findings.append(
                RuleFinding(
                    severity=Severity.WARNING,
                    category="mechanics",
                    message="APM dropped significantly in midgame — pre-assign control groups before fights.",
                    evidence={"early_apm": early, "mid_apm": mid},
                )
            )

    return findings


def _check_engagements(analysis: ReplayAnalysis) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    for engagement in analysis.engagements:
        if engagement.outcome == "heavy_loss":
            findings.append(
                RuleFinding(
                    severity=Severity.CRITICAL,
                    category="micro",
                    time=engagement.time,
                    message=(
                        f"Heavy fight loss at {_format_time(engagement.time)} — "
                        f"lost ~{engagement.minerals_lost:.0f} minerals worth of units."
                    ),
                    evidence=engagement.model_dump(),
                )
            )
    return findings


def _check_build_deviation(analysis: ReplayAnalysis) -> list[RuleFinding]:
    findings: list[RuleFinding] = []
    templates_path = settings.benchmarks_dir / "build_templates.json"
    with open(templates_path, encoding="utf-8") as handle:
        templates = json.load(handle)

    template = templates.get(analysis.player.race, {})
    opener = template.get("opener", [])
    if not opener or not analysis.build_order:
        return findings

    for benchmark in opener[:4]:
        matching = [e for e in analysis.build_order if benchmark["name"].lower() in e.name.lower()]
        if not matching:
            continue
        actual = matching[0]
        delta = actual.time - benchmark["time"]
        if delta > 30:
            findings.append(
                RuleFinding(
                    severity=Severity.INFO,
                    category="build",
                    time=actual.time,
                    message=(
                        f"{benchmark['name']} delayed by {delta:.0f}s vs {template.get('name', 'benchmark')} "
                        f"(yours: {_format_time(actual.time)}, benchmark: {_format_time(benchmark['time'])})."
                    ),
                    evidence={"benchmark_time": benchmark["time"], "actual_time": actual.time},
                )
            )

    return findings

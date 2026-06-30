from __future__ import annotations

from backend.models.schemas import CoachingPriority, CoachingReport, ReplayAnalysis, RuleFinding, Severity

SEVERITY_WEIGHT = {
    Severity.CRITICAL: 100,
    Severity.WARNING: 50,
    Severity.INFO: 10,
}


def rank_findings(findings: list[RuleFinding], top_n: int = 5) -> list[RuleFinding]:
    return sorted(
        findings,
        key=lambda f: (SEVERITY_WEIGHT.get(f.severity, 0), f.time or 0),
        reverse=True,
    )[:top_n]


def findings_to_coaching_report(findings: list[RuleFinding]) -> CoachingReport:
    ranked = rank_findings(findings, top_n=5)
    priorities = [
        CoachingPriority(
            rank=i + 1,
            title=f.category.title(),
            description=f.message,
            category=f.category,
            time=f.time,
            evidence=f.evidence,
        )
        for i, f in enumerate(ranked)
    ]

    categories = {f.category for f in ranked}
    drills = []
    if "supply" in categories:
        drills.append("Practice supply-timing: queue overlords/depots/pylons 1 supply before you need them.")
    if "economy" in categories or "macro" in categories:
        drills.append("Spend-check every 10 seconds: if minerals > 400, add production or a new base.")
    if "mechanics" in categories:
        drills.append("Run 5-minute control group drill: assign army on 1, bases on 2, production on 3.")
    if "micro" in categories:
        drills.append("Review fight replays — stutter step and focus fire before committing full army.")

    summary = (
        f"Found {len(findings)} coaching points. Top priority: {ranked[0].message}"
        if ranked
        else "No major issues detected — solid game!"
    )

    notes = [
        f"[{f.time:.0f}s] {f.message}" if f.time else f.message
        for f in ranked
        if f.time is not None
    ]

    return CoachingReport(
        summary=summary,
        priorities=priorities,
        drills=drills or ["Keep refining your build and macro — replay looks clean."],
        timestamped_notes=notes,
        llm_enabled=False,
    )

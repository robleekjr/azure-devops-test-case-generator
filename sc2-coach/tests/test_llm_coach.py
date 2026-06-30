import pytest

from backend.coaching.llm_coach import LLMCoach, _extract_json
from backend.coaching.scorer import findings_to_coaching_report
from backend.models.schemas import RuleFinding, Severity


def test_extract_json_from_markdown():
    content = 'Here is the result:\n```json\n{"summary": "good game", "priorities": [], "drills": [], "timestamped_notes": []}\n```'
    parsed = _extract_json(content)
    assert parsed is not None
    assert parsed["summary"] == "good game"


def test_llm_coach_fallback_without_api_key():
    coach = LLMCoach(api_key=None)
    from backend.models.schemas import GameResult, PlayerInfo, ReplayAnalysis, ReplayMeta

    analysis = ReplayAnalysis(
        meta=ReplayMeta(map_name="T", duration_seconds=100, game_type="1v1", game_speed="Faster"),
        player=PlayerInfo(name="P", race="Terran", result=GameResult.WIN),
        rule_findings=[
            RuleFinding(severity=Severity.WARNING, category="supply", message="blocked at 4:00"),
        ],
    )
    report = coach.generate_coaching(analysis)
    assert report.llm_enabled is False
    assert report.priorities

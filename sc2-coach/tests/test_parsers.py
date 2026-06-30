from backend.coaching.rules import evaluate_rules
from backend.coaching.scorer import findings_to_coaching_report, rank_findings
from backend.models.schemas import (
    EconomyMetrics,
    ExpansionTiming,
    GameResult,
    PlayerInfo,
    ReplayAnalysis,
    ReplayMeta,
    RuleFinding,
    Severity,
    SupplyBlock,
    TimeSeriesPoint,
)
from backend.parsers.apm import extract_apm
from backend.parsers.economy import extract_economy
from backend.parsers.engagements import extract_engagements
from tests.conftest import MockPlayer, make_mock_replay


def test_economy_extracts_supply_blocks():
    replay = make_mock_replay()
    player = replay.players[0]
    economy = extract_economy(replay, player)
    assert len(economy.supply_blocks) >= 1
    assert economy.supply_blocks[0].duration_seconds >= 3


def test_economy_detects_expansions():
    replay = make_mock_replay()
    economy = extract_economy(replay, replay.players[0])
    base_numbers = [e.base_number for e in economy.expansions]
    assert 2 in base_numbers
    assert 3 in base_numbers


def test_apm_extraction():
    replay = make_mock_replay()
    apm = extract_apm(replay, replay.players[0])
    assert apm.overall_apm == 120.0
    assert 1 in apm.apm_by_minute


def test_engagement_detection():
    replay = make_mock_replay()
    engagements = extract_engagements(replay, replay.players[0])
    assert len(engagements) >= 1
    assert engagements[0].outcome in ("heavy_loss", "moderate_loss")


def test_rule_engine_supply_and_banking():
    analysis = ReplayAnalysis(
        meta=ReplayMeta(
            map_name="Test",
            duration_seconds=720,
            game_type="1v1",
            game_speed="Faster",
        ),
        player=PlayerInfo(name="Test", race="Terran", result=GameResult.WIN),
        opponent=PlayerInfo(name="Opp", race="Zerg", result=GameResult.LOSS),
        economy=EconomyMetrics(
            supply_blocks=[
                SupplyBlock(time=262, duration_seconds=5, supply_used=200, supply_cap=200),
                SupplyBlock(time=300, duration_seconds=4, supply_used=200, supply_cap=200),
                SupplyBlock(time=400, duration_seconds=4, supply_used=200, supply_cap=200),
            ],
            unspent_minerals=[
                TimeSeriesPoint(time=360, value=200),
                TimeSeriesPoint(time=370, value=950),
                TimeSeriesPoint(time=380, value=920),
                TimeSeriesPoint(time=400, value=150),
            ],
            expansions=[
                ExpansionTiming(base_number=2, time=120, building="CommandCenter"),
                ExpansionTiming(base_number=3, time=500, building="CommandCenter"),
            ],
        ),
    )
    findings = evaluate_rules(analysis)
    categories = {f.category for f in findings}
    assert "supply" in categories
    assert "economy" in categories or "macro" in categories


def test_scorer_ranks_critical_first():
    findings = [
        RuleFinding(severity=Severity.INFO, category="build", message="minor"),
        RuleFinding(severity=Severity.CRITICAL, category="supply", message="blocked", time=100),
        RuleFinding(severity=Severity.WARNING, category="macro", message="late expand"),
    ]
    ranked = rank_findings(findings, top_n=2)
    assert ranked[0].severity == Severity.CRITICAL

    report = findings_to_coaching_report(findings)
    assert len(report.priorities) <= 5
    assert report.summary

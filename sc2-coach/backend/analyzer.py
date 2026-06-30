from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

from backend.coaching.llm_coach import LLMCoach
from backend.coaching.rules import evaluate_rules
from backend.coaching.scorer import findings_to_coaching_report
from backend.config import settings
from backend.ingest.replay_loader import (
    file_hash,
    is_1v1_ladder,
    load_replay,
    load_spawningtool_data,
    select_focus_player,
    select_opponent,
)
from backend.models.schemas import (
    GameResult,
    PlayerInfo,
    ReplayAnalysis,
    ReplayMeta,
)
from backend.parsers.apm import extract_apm
from backend.parsers.army import extract_army
from backend.parsers.build_order import extract_build_order
from backend.parsers.economy import extract_economy
from backend.parsers.engagements import extract_engagements

logger = logging.getLogger(__name__)


def _player_result(player: Any) -> GameResult:
    result = getattr(player, "result", None) or getattr(player, "pick_race", None)
    if result is None:
        return GameResult.UNKNOWN
    result_str = str(result).lower()
    if "win" in result_str:
        return GameResult.WIN
    if "loss" in result_str or "defeat" in result_str:
        return GameResult.LOSS
    return GameResult.UNKNOWN


def _build_meta(replay: Any, path: Path, fhash: str, source: str) -> ReplayMeta:
    if isinstance(replay, dict):
        return ReplayMeta(
            map_name=replay.get("map_name", "Unknown"),
            duration_seconds=float(replay.get("duration", 0)),
            game_type="1v1",
            game_speed="Normal",
            patch="unknown",
            replay_path=str(path),
            file_hash=fhash,
        )

    length = getattr(replay, "length", None)
    duration = length.seconds if length else 0
    if hasattr(length, "total_seconds"):
        duration = length.total_seconds()

    return ReplayMeta(
        map_name=getattr(replay, "map_name", None) or getattr(getattr(replay, "map", None), "name", "Unknown"),
        duration_seconds=float(duration),
        game_type=str(getattr(replay, "game_type", "1v1")),
        game_speed=str(getattr(replay, "game_speed", "Normal")),
        patch=".".join(str(v) for v in getattr(replay, "versions", ["unknown"])),
        region=str(getattr(replay, "region", "")),
        played_at=str(getattr(replay, "date", "")) if getattr(replay, "date", None) else None,
        replay_path=str(path),
        file_hash=fhash,
    )


def _build_player_info(player: Any) -> PlayerInfo:
    if isinstance(player, dict):
        return PlayerInfo(
            name=player.get("name", "Unknown"),
            race=player.get("race", "Unknown"),
            result=GameResult.UNKNOWN,
        )
    return PlayerInfo(
        name=getattr(player, "name", "Unknown"),
        race=str(getattr(player, "race", "Unknown")),
        result=_player_result(player),
        team=int(getattr(player, "team", 0) or 0),
        is_human=bool(getattr(player, "is_human", True)),
    )


def analyze_replay_file(
    path: str | Path,
    player_name: Optional[str] = None,
    use_llm: bool = True,
) -> ReplayAnalysis:
    path = Path(path)
    fhash = file_hash(path)
    preferred = player_name or settings.player_name

    replay, source = load_replay(path)
    errors: list[str] = []

    if isinstance(replay, dict):
        errors.append(f"Limited parse via s2protocol fallback: {replay.get('_fallback_error', '')}")
        meta = _build_meta(replay, path, fhash, source)
        players = replay.get("players", [])
        focus = players[0] if players else {"name": "Unknown", "race": "Unknown"}
        opponent_data = players[1] if len(players) > 1 else None
        analysis = ReplayAnalysis(
            meta=meta,
            player=_build_player_info(focus),
            opponent=_build_player_info(opponent_data) if opponent_data else None,
            parse_source=source,
            errors=errors,
        )
        analysis.rule_findings = evaluate_rules(analysis)
        analysis.coaching = (
            LLMCoach().generate_coaching(analysis) if use_llm else findings_to_coaching_report(analysis.rule_findings)
        )
        return analysis

    if not is_1v1_ladder(replay):
        errors.append("Replay may not be 1v1 ladder — analysis may be limited.")

    focus = select_focus_player(replay, preferred)
    opponent = select_opponent(replay, focus)
    spawningtool_data = load_spawningtool_data(path)

    analysis = ReplayAnalysis(
        meta=_build_meta(replay, path, fhash, source),
        player=_build_player_info(focus),
        opponent=_build_player_info(opponent) if opponent else None,
        economy=extract_economy(replay, focus),
        build_order=extract_build_order(replay, focus, spawningtool_data),
        army=extract_army(replay, focus),
        apm=extract_apm(replay, focus),
        engagements=extract_engagements(replay, focus),
        parse_source=source,
        errors=errors,
    )

    analysis.rule_findings = evaluate_rules(analysis)
    analysis.coaching = (
        LLMCoach().generate_coaching(analysis) if use_llm else findings_to_coaching_report(analysis.rule_findings)
    )
    return analysis


def analyze_and_store(
    path: str | Path,
    player_name: Optional[str] = None,
    use_llm: bool = True,
) -> tuple[ReplayAnalysis, int]:
    from backend.db.database import Database

    analysis = analyze_replay_file(path, player_name=player_name, use_llm=use_llm)
    db = Database()
    replay_id = db.save_analysis(analysis)
    return analysis, replay_id

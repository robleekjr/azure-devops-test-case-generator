from __future__ import annotations

import json
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from backend.config import settings
from backend.models.schemas import HistoryTrend, ReplayAnalysis, ReplaySummary


class Database:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or settings.db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS replays (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_hash TEXT UNIQUE NOT NULL,
                    replay_path TEXT,
                    map_name TEXT,
                    player_name TEXT,
                    player_race TEXT,
                    opponent_race TEXT,
                    result TEXT,
                    duration_seconds REAL,
                    analyzed_at TEXT NOT NULL,
                    analysis_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_replays_analyzed_at ON replays(analyzed_at DESC);
                """
            )

    def save_analysis(self, analysis: ReplayAnalysis) -> int:
        analyzed_at = datetime.now(timezone.utc).isoformat()
        payload = analysis.model_dump_json()

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO replays (
                    file_hash, replay_path, map_name, player_name, player_race,
                    opponent_race, result, duration_seconds, analyzed_at, analysis_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(file_hash) DO UPDATE SET
                    replay_path=excluded.replay_path,
                    analyzed_at=excluded.analyzed_at,
                    analysis_json=excluded.analysis_json
                """,
                (
                    analysis.meta.file_hash,
                    analysis.meta.replay_path,
                    analysis.meta.map_name,
                    analysis.player.name,
                    analysis.player.race,
                    analysis.opponent.race if analysis.opponent else "",
                    analysis.player.result.value,
                    analysis.meta.duration_seconds,
                    analyzed_at,
                    payload,
                ),
            )
            if cursor.lastrowid:
                return cursor.lastrowid

            row = conn.execute(
                "SELECT id FROM replays WHERE file_hash = ?",
                (analysis.meta.file_hash,),
            ).fetchone()
            return int(row["id"])

    def get_analysis(self, replay_id: int) -> Optional[ReplayAnalysis]:
        with self._connect() as conn:
            row = conn.execute("SELECT analysis_json FROM replays WHERE id = ?", (replay_id,)).fetchone()
        if not row:
            return None
        return ReplayAnalysis.model_validate_json(row["analysis_json"])

    def list_replays(self, limit: int = 20) -> list[ReplaySummary]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, file_hash, map_name, player_name, player_race,
                       opponent_race, result, duration_seconds, analyzed_at, analysis_json
                FROM replays ORDER BY analyzed_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()

        summaries: list[ReplaySummary] = []
        for row in rows:
            analysis = json.loads(row["analysis_json"])
            finding_count = len(analysis.get("rule_findings", []))
            summaries.append(
                ReplaySummary(
                    id=row["id"],
                    file_hash=row["file_hash"],
                    map_name=row["map_name"],
                    player_name=row["player_name"],
                    player_race=row["player_race"],
                    opponent_race=row["opponent_race"],
                    result=row["result"],
                    duration_seconds=row["duration_seconds"],
                    analyzed_at=row["analyzed_at"],
                    finding_count=finding_count,
                )
            )
        return summaries

    def get_history_trends(self, limit: int = 20) -> HistoryTrend:
        summaries = self.list_replays(limit=limit)
        wins = sum(1 for s in summaries if s.result == "win")
        losses = sum(1 for s in summaries if s.result == "loss")
        total = len(summaries)

        issue_counter: Counter[str] = Counter()
        for summary in summaries:
            analysis = self.get_analysis(summary.id)
            if not analysis:
                continue
            for finding in analysis.rule_findings:
                issue_counter[finding.category] += 1

        recurring = [
            {"category": cat, "count": count}
            for cat, count in issue_counter.most_common(5)
        ]

        return HistoryTrend(
            total_replays=total,
            wins=wins,
            losses=losses,
            win_rate=wins / total if total else 0.0,
            recurring_issues=recurring,
            recent_summaries=summaries,
        )

    def get_by_hash(self, file_hash: str) -> Optional[ReplayAnalysis]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT analysis_json FROM replays WHERE file_hash = ?",
                (file_hash,),
            ).fetchone()
        if not row:
            return None
        return ReplayAnalysis.model_validate_json(row["analysis_json"])

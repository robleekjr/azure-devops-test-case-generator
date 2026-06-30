from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class GameResult(str, Enum):
    WIN = "win"
    LOSS = "loss"
    UNKNOWN = "unknown"


class PlayerInfo(BaseModel):
    name: str
    race: str
    result: GameResult = GameResult.UNKNOWN
    team: int = 0
    is_human: bool = True


class ReplayMeta(BaseModel):
    map_name: str
    duration_seconds: float
    game_type: str
    game_speed: str
    patch: str = ""
    region: str = ""
    played_at: Optional[str] = None
    replay_path: Optional[str] = None
    file_hash: Optional[str] = None


class TimeSeriesPoint(BaseModel):
    time: float
    value: float


class SupplyBlock(BaseModel):
    time: float
    duration_seconds: float
    supply_used: int
    supply_cap: int


class ExpansionTiming(BaseModel):
    base_number: int
    time: float
    building: str


class EconomyMetrics(BaseModel):
    workers_over_time: list[TimeSeriesPoint] = Field(default_factory=list)
    minerals_collected_rate: list[TimeSeriesPoint] = Field(default_factory=list)
    vespene_collected_rate: list[TimeSeriesPoint] = Field(default_factory=list)
    unspent_minerals: list[TimeSeriesPoint] = Field(default_factory=list)
    unspent_vespene: list[TimeSeriesPoint] = Field(default_factory=list)
    supply_used: list[TimeSeriesPoint] = Field(default_factory=list)
    supply_cap: list[TimeSeriesPoint] = Field(default_factory=list)
    supply_blocks: list[SupplyBlock] = Field(default_factory=list)
    expansions: list[ExpansionTiming] = Field(default_factory=list)
    early_game: dict[str, float] = Field(default_factory=dict)
    mid_game: dict[str, float] = Field(default_factory=dict)
    late_game: dict[str, float] = Field(default_factory=dict)


class BuildOrderEvent(BaseModel):
    time: float
    name: str
    supply: int = 0
    event_type: str = "unit"


class ArmyMetrics(BaseModel):
    supply_over_time: list[TimeSeriesPoint] = Field(default_factory=list)
    army_value_over_time: list[TimeSeriesPoint] = Field(default_factory=list)
    composition_at_key_times: dict[str, dict[str, int]] = Field(default_factory=dict)


class APMMetrics(BaseModel):
    overall_apm: float = 0.0
    overall_epm: float = 0.0
    apm_by_minute: dict[int, float] = Field(default_factory=dict)
    epm_by_minute: dict[int, float] = Field(default_factory=dict)


class Engagement(BaseModel):
    time: float
    location: Optional[tuple[float, float]] = None
    units_lost: dict[str, int] = Field(default_factory=dict)
    minerals_lost: float = 0.0
    outcome: str = "unknown"


class RuleFinding(BaseModel):
    severity: Severity
    category: str
    time: Optional[float] = None
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class CoachingPriority(BaseModel):
    rank: int
    title: str
    description: str
    category: str
    time: Optional[float] = None
    evidence: dict[str, Any] = Field(default_factory=dict)


class CoachingReport(BaseModel):
    summary: str = ""
    priorities: list[CoachingPriority] = Field(default_factory=list)
    drills: list[str] = Field(default_factory=list)
    timestamped_notes: list[str] = Field(default_factory=list)
    llm_enabled: bool = False


class ReplayAnalysis(BaseModel):
    meta: ReplayMeta
    player: PlayerInfo
    opponent: Optional[PlayerInfo] = None
    economy: EconomyMetrics = Field(default_factory=EconomyMetrics)
    build_order: list[BuildOrderEvent] = Field(default_factory=list)
    army: ArmyMetrics = Field(default_factory=ArmyMetrics)
    apm: APMMetrics = Field(default_factory=APMMetrics)
    engagements: list[Engagement] = Field(default_factory=list)
    rule_findings: list[RuleFinding] = Field(default_factory=list)
    coaching: CoachingReport = Field(default_factory=CoachingReport)
    parse_source: str = "sc2reader"
    errors: list[str] = Field(default_factory=list)


class ReplaySummary(BaseModel):
    id: int
    file_hash: str
    map_name: str
    player_name: str
    player_race: str
    opponent_race: str
    result: str
    duration_seconds: float
    analyzed_at: str
    finding_count: int


class HistoryTrend(BaseModel):
    total_replays: int
    wins: int
    losses: int
    win_rate: float
    recurring_issues: list[dict[str, Any]] = Field(default_factory=list)
    recent_summaries: list[ReplaySummary] = Field(default_factory=list)

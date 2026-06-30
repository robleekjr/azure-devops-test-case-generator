"""Mock replay objects for unit testing without real .SC2Replay files."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any


@dataclass
class MockPlayer:
    name: str = "TestPlayer"
    race: str = "Terran"
    pid: int = 1
    result: str = "Win"
    is_human: bool = True
    team: int = 1
    apm: float = 120.0
    epm: float = 95.0
    stats: dict = field(default_factory=lambda: {1: {"apm": 130}, 2: {"apm": 125}, 5: {"apm": 60}, 6: {"apm": 55}})


class PlayerStatsEvent:
    def __init__(self, frame: int, pid: int, **kwargs):
        self.frame = frame
        self.pid = pid
        self.food_used = kwargs.get("food_used", 50)
        self.food_made = kwargs.get("food_made", 55)
        self.food_army = kwargs.get("food_army", 30)
        self.minerals_collection_rate = kwargs.get("minerals_collection_rate", 800)
        self.vespene_collection_rate = kwargs.get("vespene_collection_rate", 200)
        self.minerals_current = kwargs.get("minerals_current", 100)
        self.vespene_current = kwargs.get("vespene_current", 50)
        self.minerals_used_current_army = kwargs.get("minerals_used_current_army", 500)
        self.vespene_used_current_army = kwargs.get("vespene_used_current_army", 200)


class UnitBornEvent:
    def __init__(self, frame: int, unit: Any):
        self.frame = frame
        self.unit = unit


class UnitDiedEvent:
    def __init__(self, frame: int, unit: Any):
        self.frame = frame
        self.unit = unit


def make_mock_replay(
    player: MockPlayer | None = None,
    opponent: MockPlayer | None = None,
    duration_seconds: float = 720,
) -> Any:
    player = player or MockPlayer()
    opponent = opponent or MockPlayer(name="Opponent", race="Zerg", pid=2, result="Loss", team=2)

    events = []
    for frame in range(0, int(duration_seconds * 16), 160):
        t_min = frame / 16 / 60
        unspent = 900 if 6 <= t_min <= 6.5 else 200
        cap = 55 if frame < 4000 else 60
        used = cap if frame in (3800, 3900, 4000) else min(50, cap - 1)

        for pid in (player.pid, opponent.pid):
            events.append(
                PlayerStatsEvent(frame=frame, pid=pid, food_used=used, food_made=cap, minerals_current=unspent)
            )

    events.append(
        UnitBornEvent(
            frame=4800,
            unit=SimpleNamespace(name="CommandCenter", owner=player, is_building=True),
        )
    )
    events.append(
        UnitBornEvent(
            frame=7200,
            unit=SimpleNamespace(name="CommandCenter", owner=player, is_building=True),
        )
    )
    events.append(
        UnitBornEvent(
            frame=12000,
            unit=SimpleNamespace(name="CommandCenter", owner=player, is_building=True),
        )
    )

    for frame in range(5000, 5200, 20):
        events.append(
            UnitDiedEvent(
                frame=frame,
                unit=SimpleNamespace(
                    name="Marine",
                    owner=player,
                    is_building=False,
                    is_worker=False,
                    location=SimpleNamespace(x=50.0, y=50.0),
                ),
            )
        )

    replay = SimpleNamespace(
        players=[player, opponent],
        events=events,
        game_fps=16,
        game_type="1v1",
        real_type="Ladder",
        map_name="Test Map",
        game_speed="Faster",
        versions=["5", "0", "0"],
        region="us",
        date=None,
        length=SimpleNamespace(seconds=duration_seconds, total_seconds=lambda: duration_seconds),
        objects={},
    )
    return replay

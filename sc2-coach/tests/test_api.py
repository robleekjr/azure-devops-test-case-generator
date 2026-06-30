import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.db.database import Database
from backend.main import app
from backend.models.schemas import GameResult, PlayerInfo, ReplayAnalysis, ReplayMeta


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_analysis():
    return ReplayAnalysis(
        meta=ReplayMeta(
            map_name="Test Map",
            duration_seconds=600,
            game_type="1v1",
            game_speed="Faster",
            file_hash="abc123",
        ),
        player=PlayerInfo(name="Player1", race="Terran", result=GameResult.WIN),
        opponent=PlayerInfo(name="Player2", race="Zerg", result=GameResult.LOSS),
    )


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_replays_empty(client):
    response = client.get("/replays")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_database_save_and_retrieve(sample_analysis, tmp_path):
    db = Database(db_path=tmp_path / "test.db")
    replay_id = db.save_analysis(sample_analysis)
    assert replay_id > 0

    loaded = db.get_analysis(replay_id)
    assert loaded is not None
    assert loaded.meta.map_name == "Test Map"
    assert loaded.player.name == "Player1"


def test_database_history(sample_analysis, tmp_path):
    db = Database(db_path=tmp_path / "test.db")
    db.save_analysis(sample_analysis)
    trend = db.get_history_trends()
    assert trend.total_replays == 1
    assert trend.wins == 1


def test_analyze_invalid_file(client):
    response = client.post(
        "/analyze",
        files={"file": ("bad.txt", b"not a replay", "text/plain")},
    )
    assert response.status_code == 400

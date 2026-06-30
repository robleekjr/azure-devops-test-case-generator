from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any, Optional

import sc2reader
from sc2reader.engine.plugins import APMTracker, SelectionTracker

logger = logging.getLogger(__name__)

_PLUGINS_REGISTERED = False


def _ensure_plugins() -> None:
    global _PLUGINS_REGISTERED
    if not _PLUGINS_REGISTERED:
        sc2reader.engine.register_plugin(SelectionTracker())
        sc2reader.engine.register_plugin(APMTracker())
        _PLUGINS_REGISTERED = True


def file_hash(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_replay_sc2reader(path: str | Path) -> Any:
    _ensure_plugins()
    return sc2reader.load_replay(str(path), load_level=4, load_map=False)


def load_replay_s2protocol(path: str | Path) -> dict[str, Any]:
    """Fallback parser using Blizzard's s2protocol for metadata extraction."""
    import mpyq
    import s2protocol

    archive = mpyq.MPQArchive(str(path))
    contents = archive.read_file("replay.details")
    if contents is None:
        raise ValueError("replay.details not found in archive")

    decoder = s2protocol.build_decoder(archive.header["user_data_header"]["content"])
    details = decoder.decode_replay_details(contents)

    return {
        "map_name": details.get("m_title", "Unknown"),
        "game_type": details.get("m_gameType", 0),
        "players": [
            {
                "name": p.get("m_name", "Unknown"),
                "race": _race_name(p.get("m_race", 0)),
            }
            for p in details.get("m_playerList", [])
        ],
        "duration": details.get("m_timeLocalOffset", 0),
    }


def _race_name(race_id: int) -> str:
    return {1: "Terran", 2: "Zerg", 3: "Protoss", 4: "Random"}.get(race_id, "Unknown")


def load_replay(path: str | Path) -> tuple[Any, str]:
    """
    Load replay with sc2reader, falling back to s2protocol on failure.
    Returns (replay_object_or_dict, source_name).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Replay not found: {path}")

    try:
        replay = load_replay_sc2reader(path)
        return replay, "sc2reader"
    except Exception as exc:
        logger.warning("sc2reader failed for %s: %s — trying s2protocol", path, exc)
        try:
            fallback = load_replay_s2protocol(path)
            fallback["_fallback_error"] = str(exc)
            return fallback, "s2protocol"
        except Exception as fallback_exc:
            raise RuntimeError(
                f"Failed to parse replay with sc2reader ({exc}) and s2protocol ({fallback_exc})"
            ) from fallback_exc


def load_spawningtool_data(path: str | Path) -> Optional[dict[str, Any]]:
    try:
        from spawningtool.parser import parse_replay

        return parse_replay(str(path))
    except Exception as exc:
        logger.warning("spawningtool parse failed for %s: %s", path, exc)
        return None


def is_1v1_ladder(replay: Any) -> bool:
    if isinstance(replay, dict):
        return True
    game_type = getattr(replay, "game_type", "") or ""
    real_type = getattr(replay, "real_type", "") or ""
    combined = f"{game_type} {real_type}".lower()
    if "1v1" in combined or "ladder" in combined or "ranked" in combined:
        return True
    humans = [p for p in getattr(replay, "players", []) if getattr(p, "is_human", True)]
    return len(humans) == 2


def select_focus_player(replay: Any, preferred_name: Optional[str] = None) -> Any:
    if isinstance(replay, dict):
        players = replay.get("players", [])
        if preferred_name:
            for p in players:
                if p.get("name") == preferred_name:
                    return p
        return players[0] if players else None

    humans = [p for p in replay.players if getattr(p, "is_human", True)]
    if preferred_name:
        for player in humans:
            if player.name == preferred_name:
                return player
    return humans[0] if humans else replay.players[0]


def select_opponent(replay: Any, focus_player: Any) -> Optional[Any]:
    if isinstance(replay, dict):
        players = replay.get("players", [])
        focus_name = focus_player.get("name") if isinstance(focus_player, dict) else None
        for p in players:
            if p.get("name") != focus_name:
                return p
        return None

    focus_pid = getattr(focus_player, "pid", None)
    for player in replay.players:
        if getattr(player, "pid", None) != focus_pid and getattr(player, "is_human", True):
            return player
    return None

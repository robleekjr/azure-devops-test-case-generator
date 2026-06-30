from unittest.mock import patch

from backend.ingest.folder_watcher import FolderWatcher, ReplayFileHandler


def test_folder_watcher_requires_path():
    watcher = FolderWatcher(watch_path=None)
    try:
        watcher.start()
        assert False, "Should raise ValueError"
    except ValueError as exc:
        assert "REPLAY_WATCH_PATH" in str(exc)


def test_replay_file_handler_skips_non_replay(tmp_path):
    handler = ReplayFileHandler(use_llm=False)
    txt = tmp_path / "notes.txt"
    txt.write_text("hello")
    handler.on_created(type("E", (), {"is_directory": False, "src_path": str(txt)})())
    assert len(handler._seen_hashes) == 0

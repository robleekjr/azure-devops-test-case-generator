from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Callable, Optional

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from backend.analyzer import analyze_and_store
from backend.config import settings
from backend.ingest.replay_loader import file_hash

logger = logging.getLogger(__name__)


class ReplayFileHandler(FileSystemEventHandler):
    def __init__(
        self,
        on_analyzed: Optional[Callable[[str, int], None]] = None,
        use_llm: bool = True,
    ):
        self.on_analyzed = on_analyzed
        self.use_llm = use_llm
        self._seen_hashes: set[str] = set()

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() != ".sc2replay":
            return
        self._process(path)

    def on_modified(self, event) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() != ".sc2replay":
            return
        self._process(path)

    def _process(self, path: Path) -> None:
        try:
            fhash = file_hash(path)
            if fhash in self._seen_hashes:
                return
            self._seen_hashes.add(fhash)

            logger.info("Analyzing new replay: %s", path)
            analysis, replay_id = analyze_and_store(path, use_llm=self.use_llm)
            logger.info(
                "Analyzed replay %s (id=%d, findings=%d)",
                path.name,
                replay_id,
                len(analysis.rule_findings),
            )
            if self.on_analyzed:
                self.on_analyzed(str(path), replay_id)
        except Exception as exc:
            logger.error("Failed to analyze %s: %s", path, exc)


class FolderWatcher:
    def __init__(
        self,
        watch_path: Optional[str] = None,
        on_analyzed: Optional[Callable[[str, int], None]] = None,
        use_llm: bool = True,
    ):
        self.watch_path = watch_path or settings.replay_watch_path
        self.on_analyzed = on_analyzed
        self.use_llm = use_llm
        self._observer: Optional[Observer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if not self.watch_path:
            raise ValueError("REPLAY_WATCH_PATH is not configured")
        path = Path(self.watch_path)
        if not path.exists():
            raise FileNotFoundError(f"Watch path does not exist: {path}")

        handler = ReplayFileHandler(on_analyzed=self.on_analyzed, use_llm=self.use_llm)
        self._observer = Observer()
        self._observer.schedule(handler, str(path), recursive=True)
        self._observer.start()
        logger.info("Watching replay folder: %s", path)

    def stop(self) -> None:
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None

    def is_running(self) -> bool:
        return self._observer is not None and self._observer.is_alive()

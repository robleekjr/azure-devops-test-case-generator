from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.analyzer import analyze_and_store, analyze_replay_file
from backend.config import settings
from backend.db.database import Database
from backend.ingest.folder_watcher import FolderWatcher
from backend.models.schemas import HistoryTrend, ReplayAnalysis, ReplaySummary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="SC2 Replay Coach", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_db = Database()
_watcher: Optional[FolderWatcher] = None


class AnalyzeRequest(BaseModel):
    replay_path: str
    player_name: Optional[str] = None
    use_llm: bool = True


class WatchRequest(BaseModel):
    watch_path: Optional[str] = None
    use_llm: bool = True


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "watcher_running": _watcher.is_running() if _watcher else False,
        "watch_path": settings.replay_watch_path,
    }


@app.post("/analyze", response_model=ReplayAnalysis)
async def analyze_upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    player_name: Optional[str] = None,
    use_llm: bool = True,
    store: bool = True,
) -> ReplayAnalysis:
    if not file.filename or not file.filename.lower().endswith(".sc2replay"):
        raise HTTPException(status_code=400, detail="File must be a .SC2Replay")

    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        if store:
            analysis, _ = analyze_and_store(tmp_path, player_name=player_name, use_llm=use_llm)
        else:
            analysis = analyze_replay_file(tmp_path, player_name=player_name, use_llm=use_llm)
        return analysis
    except Exception as exc:
        logger.exception("Analyze failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@app.post("/analyze/path", response_model=ReplayAnalysis)
def analyze_path(request: AnalyzeRequest) -> ReplayAnalysis:
    path = Path(request.replay_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Replay not found: {path}")
    try:
        analysis, _ = analyze_and_store(
            path,
            player_name=request.player_name,
            use_llm=request.use_llm,
        )
        return analysis
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/replays", response_model=list[ReplaySummary])
def list_replays(limit: int = 20) -> list[ReplaySummary]:
    return _db.list_replays(limit=limit)


@app.get("/replays/{replay_id}", response_model=ReplayAnalysis)
def get_replay(replay_id: int) -> ReplayAnalysis:
    analysis = _db.get_analysis(replay_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Replay not found")
    return analysis


@app.get("/history", response_model=HistoryTrend)
def get_history(limit: int = 20) -> HistoryTrend:
    return _db.get_history_trends(limit=limit)


@app.post("/watch/start")
def start_watcher(request: WatchRequest) -> dict:
    global _watcher
    if _watcher and _watcher.is_running():
        return {"status": "already_running", "watch_path": settings.replay_watch_path}

    watch_path = request.watch_path or settings.replay_watch_path
    _watcher = FolderWatcher(watch_path=watch_path, use_llm=request.use_llm)
    try:
        _watcher.start()
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "started", "watch_path": watch_path}


@app.post("/watch/stop")
def stop_watcher() -> dict:
    global _watcher
    if _watcher:
        _watcher.stop()
        _watcher = None
    return {"status": "stopped"}


def run() -> None:
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )


if __name__ == "__main__":
    run()

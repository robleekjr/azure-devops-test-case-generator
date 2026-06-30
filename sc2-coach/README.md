# SC2 Replay Coach

A local-first StarCraft II replay analyzer that parses `.SC2Replay` files, extracts macro/micro/build metrics, and provides actionable coaching via rule-based checks plus optional LLM narrative.

## Features

- Parse 1v1 ladder replays with economy, build order, APM, army, and engagement metrics
- Rule-based coaching with severity-ranked findings (supply blocks, banking, late expansions)
- Optional OpenAI-powered coaching grounded in parsed replay data
- FastAPI backend with Streamlit dashboard
- Replay folder watcher for automatic analysis
- SQLite history tracking and recurring mistake detection

## Quick Start

```bash
cd sc2-coach
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env       # Edit with your settings
```

### Run API server

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### Run Streamlit dashboard

```bash
streamlit run streamlit_app.py
```

### Analyze a replay from CLI

```bash
python -c "from backend.analyzer import analyze_replay_file; import json; print(json.dumps(analyze_replay_file('path/to/replay.SC2Replay'), indent=2, default=str))"
```

## Replay folder locations

- **Windows:** `Documents\StarCraft II\Accounts\<account>\Replays\Multiplayer`
- **macOS:** `Documents/StarCraft II/Accounts/.../Replays/Multiplayer`

Set `REPLAY_WATCH_PATH` in `.env` to enable automatic folder watching.

## Architecture

```
Replay → sc2reader/spawningtool → Metrics → Rules → LLM (optional) → Dashboard
```

## Tests

```bash
pytest tests/ -v
```

## License

MIT

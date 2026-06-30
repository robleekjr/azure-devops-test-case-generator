"""SC2 Replay Coach Streamlit dashboard."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import plotly.graph_objects as go
import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"


def main() -> None:
    st.set_page_config(page_title="SC2 Replay Coach", page_icon="🎮", layout="wide")
    st.title("SC2 Replay Coach")
    st.caption("Upload a replay for macro, build, and coaching analysis.")

    tab_upload, tab_history, tab_watch = st.tabs(["Analyze", "History", "Folder Watch"])

    with tab_upload:
        _render_upload_tab()

    with tab_history:
        _render_history_tab()

    with tab_watch:
        _render_watch_tab()


def _render_upload_tab() -> None:
    uploaded = st.file_uploader("Drop a .SC2Replay file", type=["sc2replay"])
    player_name = st.text_input("Your player name (optional)", "")
    use_llm = st.checkbox("Use LLM coaching (requires OPENAI_API_KEY)", value=False)

    if uploaded and st.button("Analyze Replay", type="primary"):
        with st.spinner("Analyzing replay..."):
            try:
                analysis = _analyze_via_api(uploaded, player_name, use_llm)
                _render_analysis(analysis)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
                st.info("Make sure the API server is running: `uvicorn backend.main:app --reload`")


def _analyze_via_api(uploaded, player_name: str, use_llm: bool) -> dict:
    files = {"file": (uploaded.name, uploaded.getvalue(), "application/octet-stream")}
    params = {"use_llm": str(use_llm).lower(), "store": "true"}
    if player_name:
        params["player_name"] = player_name

    response = requests.post(f"{API_BASE}/analyze", files=files, params=params, timeout=120)
    response.raise_for_status()
    return response.json()


def _render_analysis(analysis: dict) -> None:
    meta = analysis.get("meta", {})
    player = analysis.get("player", {})
    opponent = analysis.get("opponent") or {}
    coaching = analysis.get("coaching", {})

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Map", meta.get("map_name", "?"))
    col2.metric("Result", player.get("result", "?").upper())
    col3.metric("Matchup", f"{player.get('race', '?')} vs {opponent.get('race', '?')}")
    duration = meta.get("duration_seconds", 0)
    col4.metric("Duration", f"{int(duration // 60)}:{int(duration % 60):02d}")

    st.subheader("Coaching Report")
    st.write(coaching.get("summary", ""))

    priorities = coaching.get("priorities", [])
    if priorities:
        for p in priorities:
            time_str = f" @ {int(p['time'] // 60)}:{int(p['time'] % 60):02d}" if p.get("time") else ""
            st.markdown(f"**#{p.get('rank')} {p.get('title')}**{time_str}: {p.get('description')}")

    drills = coaching.get("drills", [])
    if drills:
        st.markdown("**Practice drills:**")
        for drill in drills:
            st.markdown(f"- {drill}")

    chart_tab1, chart_tab2, chart_tab3 = st.tabs(["Economy", "APM", "Build Order"])

    with chart_tab1:
        economy = analysis.get("economy", {})
        _plot_economy(economy)

    with chart_tab2:
        apm = analysis.get("apm", {})
        _plot_apm(apm)

    with chart_tab3:
        build = analysis.get("build_order", [])
        _render_build_order(build)

    with st.expander("Full analysis JSON"):
        st.json(analysis)


def _plot_economy(economy: dict) -> None:
    fig = go.Figure()
    for label, key, color in [
        ("Workers", "workers_over_time", "green"),
        ("Unspent Minerals", "unspent_minerals", "gold"),
        ("Supply Used", "supply_used", "blue"),
    ]:
        series = economy.get(key, [])
        if series:
            fig.add_trace(
                go.Scatter(
                    x=[p["time"] / 60 for p in series],
                    y=[p["value"] for p in series],
                    name=label,
                    line=dict(color=color),
                )
            )
    fig.update_layout(title="Economy Over Time", xaxis_title="Minutes", yaxis_title="Value")
    st.plotly_chart(fig, use_container_width=True)

    blocks = economy.get("supply_blocks", [])
    if blocks:
        st.warning(f"Supply blocks detected: {len(blocks)}")
        for block in blocks[:5]:
            st.write(
                f"- {int(block['time'] // 60)}:{int(block['time'] % 60):02d} "
                f"({block['duration_seconds']:.0f}s at {block['supply_used']}/{block['supply_cap']})"
            )


def _plot_apm(apm: dict) -> None:
    col1, col2 = st.columns(2)
    col1.metric("Overall APM", f"{apm.get('overall_apm', 0):.0f}")
    col2.metric("Overall EPM", f"{apm.get('overall_epm', 0):.0f}")

    by_minute = apm.get("apm_by_minute", {})
    if by_minute:
        fig = go.Figure()
        minutes = sorted(int(m) for m in by_minute.keys())
        fig.add_trace(
            go.Bar(x=minutes, y=[by_minute[str(m)] if str(m) in by_minute else by_minute.get(m, 0) for m in minutes], name="APM")
        )
        fig.update_layout(title="APM by Minute", xaxis_title="Minute", yaxis_title="APM")
        st.plotly_chart(fig, use_container_width=True)


def _render_build_order(build_order: list) -> None:
    if not build_order:
        st.info("No build order data available.")
        return
    for event in build_order[:40]:
        t = event.get("time", 0)
        st.text(f"{int(t // 60)}:{int(t % 60):02d}  [{event.get('supply', 0)}]  {event.get('name')}")


def _render_history_tab() -> None:
    try:
        response = requests.get(f"{API_BASE}/history", timeout=10)
        response.raise_for_status()
        history = response.json()
    except Exception as exc:
        st.error(f"Could not load history: {exc}")
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Replays", history.get("total_replays", 0))
    col2.metric("Win Rate", f"{history.get('win_rate', 0) * 100:.0f}%")
    col3.metric("Wins / Losses", f"{history.get('wins', 0)} / {history.get('losses', 0)}")

    recurring = history.get("recurring_issues", [])
    if recurring:
        st.subheader("Recurring Issues")
        for issue in recurring:
            st.write(f"- **{issue['category']}**: {issue['count']} games")

    summaries = history.get("recent_summaries", [])
    if summaries:
        st.subheader("Recent Replays")
        for s in summaries:
            st.write(
                f"#{s['id']} {s['map_name']} — {s['player_race']} vs {s['opponent_race']} "
                f"({s['result']}) — {s['finding_count']} findings"
            )


def _render_watch_tab() -> None:
    watch_path = st.text_input("Replay folder path", "")
    use_llm = st.checkbox("Use LLM for auto-analyzed replays", value=False)

    col1, col2 = st.columns(2)
    if col1.button("Start Watching"):
        try:
            payload = {"watch_path": watch_path or None, "use_llm": use_llm}
            response = requests.post(f"{API_BASE}/watch/start", json=payload, timeout=10)
            response.raise_for_status()
            st.success(f"Watcher started: {response.json()}")
        except Exception as exc:
            st.error(str(exc))

    if col2.button("Stop Watching"):
        try:
            response = requests.post(f"{API_BASE}/watch/stop", timeout=10)
            response.raise_for_status()
            st.info("Watcher stopped.")
        except Exception as exc:
            st.error(str(exc))


if __name__ == "__main__":
    main()

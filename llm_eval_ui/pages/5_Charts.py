"""
Charts page — analytics charts over time.

UX-must-have-3: Setup guard.
UX-must-have-9: Time-window radio [7d, 30d, 90d, All] controls all 3 charts.
                Empty state: st.info("No evaluation data yet. Run an eval first.")
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import streamlit as st

from llm_eval_ui.dao_cache import get_dao
from llm_eval_ui.state import init_session_state
from llm_eval_ui.widgets import error_panel, setup_guard

if "settings" not in st.session_state:
    init_session_state()

setup_guard()

settings = st.session_state["settings"]

dao = get_dao(settings.db_path)

st.title("Charts")
st.markdown("Analytics over evaluation history.")

# ---------------------------------------------------------------------------
# Time window selector (UX-must-have-9)
# ---------------------------------------------------------------------------

window = st.radio(
    "Time Window",
    options=["7d", "30d", "90d", "All"],
    horizontal=True,
)

now = datetime.now(timezone.utc)
window_map = {
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
    "90d": timedelta(days=90),
}

if window == "All":
    since_str = "2000-01-01T00:00:00.000000Z"
else:
    delta = window_map[window]
    since_dt = now - delta
    since_str = since_dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

try:
    results = dao.get_since(since_str)
except Exception as e:
    error_panel(e)
    st.stop()

if not results:
    st.info("No evaluation data yet. Run an eval first.")
    st.stop()

# Build dataframe
import pandas as pd

df = pd.DataFrame([
    {
        "timestamp": r.timestamp,
        "model": r.model,
        "mode": r.mode.value,
        "score": r.score,
        "passed": 1 if r.passed else 0,
        "cost_usd": r.cost_usd,
    }
    for r in results
])

# Parse timestamps
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
df = df.sort_values("timestamp")

# ---------------------------------------------------------------------------
# Chart 1: Score over time (per model)
# ---------------------------------------------------------------------------

st.subheader("Score Over Time")

if df.empty:
    st.info("No evaluation data yet. Run an eval first.")
else:
    models = df["model"].unique().tolist()
    score_df = df.pivot_table(
        index="timestamp", columns="model", values="score", aggfunc="mean"
    )
    st.line_chart(score_df, use_container_width=True)

# ---------------------------------------------------------------------------
# Chart 2: Pass rate (per model)
# ---------------------------------------------------------------------------

st.subheader("Pass Rate by Model")

if df.empty:
    st.info("No evaluation data yet. Run an eval first.")
else:
    pass_rate_df = df.groupby("model").agg(
        pass_rate=("passed", "mean"),
        total=("passed", "count"),
    ).reset_index()
    pass_rate_df["pass_rate"] = pass_rate_df["pass_rate"].round(3)
    st.bar_chart(pass_rate_df.set_index("model")["pass_rate"], use_container_width=True)

    # Table summary
    st.dataframe(pass_rate_df, use_container_width=True)

# ---------------------------------------------------------------------------
# Chart 3: Cumulative cost over time
# ---------------------------------------------------------------------------

st.subheader("Cumulative Cost (USD)")

if df.empty or df["cost_usd"].sum() == 0:
    st.info("No cost data available. Token counts may not be surfaced by the API in this version.")
else:
    cost_df = df.set_index("timestamp")[["cost_usd"]].cumsum()
    st.line_chart(cost_df, use_container_width=True)
    total_cost = df["cost_usd"].sum()
    st.metric("Total Cost (USD)", f"${total_cost:.6f}")

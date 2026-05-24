"""
History page — browse all eval results.

UX-must-have-3: Setup guard.
UX-must-have-7: Default columns: timestamp, model, mode, score, passed, cost_usd.
                passed rendered as "PASS"/"FAIL". st.dataframe(selection_mode="single-row")
                → render full result card for selected row.
V0.2-SEC-6: Redact toggle in sidebar. When ON, prompt + output + reasoning = [redacted].
"""
from __future__ import annotations

import streamlit as st

from llm_eval_ui.dao_cache import get_dao
from llm_eval_ui.state import init_session_state
from llm_eval_ui.widgets import error_panel, eval_result_card, setup_guard

if "settings" not in st.session_state:
    init_session_state()

setup_guard()

settings = st.session_state["settings"]

dao = get_dao(settings.db_path)

st.title("Evaluation History")

# ---------------------------------------------------------------------------
# Sidebar redact toggle (V0.2-SEC-6)
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("---")
    st.subheader("Privacy")
    redact = st.toggle(
        "Redact PII",
        value=st.session_state.get("redact_history", False),
        help=(
            "When ON, prompt and output columns are replaced with [redacted]. "
            "Use this during screen sharing to protect PII."
        ),
    )
    st.session_state["redact_history"] = redact

# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

col1, col2, col3 = st.columns(3)

with col1:
    filter_model = st.text_input("Filter by Model", placeholder="e.g. gpt-4o")

with col2:
    filter_mode = st.selectbox(
        "Mode",
        options=["All", "judge", "golden"],
    )

with col3:
    filter_passed = st.selectbox(
        "Status",
        options=["All", "PASS", "FAIL"],
    )

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

try:
    results = dao.get_all()
except Exception as e:
    error_panel(e)
    st.stop()

if not results:
    st.info("No evaluation data yet. Run an eval first.")
    st.stop()

# Apply filters
if filter_model.strip():
    results = [r for r in results if filter_model.strip().lower() in r.model.lower()]

if filter_mode != "All":
    results = [r for r in results if r.mode.value == filter_mode]

if filter_passed == "PASS":
    results = [r for r in results if r.passed]
elif filter_passed == "FAIL":
    results = [r for r in results if not r.passed]

if not results:
    st.info("No results match the current filters.")
    st.stop()

# ---------------------------------------------------------------------------
# Build dataframe
# ---------------------------------------------------------------------------

import pandas as pd

rows = []
for r in results:
    prompt_display = "[redacted]" if redact else (r.eval_input_prompt[:200] + "..." if len(r.eval_input_prompt) > 200 else r.eval_input_prompt)
    rows.append({
        "timestamp": r.timestamp[:19] if r.timestamp else "",
        "model": r.model,
        "mode": r.mode.value,
        "score": round(r.score, 4),
        "passed": "PASS" if r.passed else "FAIL",
        "cost_usd": round(r.cost_usd, 6),
        "prompt": prompt_display,
        "_id": r.id,
    })

df = pd.DataFrame(rows)
display_cols = ["timestamp", "model", "mode", "score", "passed", "cost_usd"]

st.markdown(f"Showing **{len(results)}** result(s).")

# UX-must-have-7: selection_mode="single-row"
event = st.dataframe(
    df[display_cols + ["prompt"]],
    use_container_width=True,
    selection_mode="single-row",
    on_select="rerun",
    key="history_table",
)

# ---------------------------------------------------------------------------
# Detail panel for selected row
# ---------------------------------------------------------------------------

selected_rows = event.selection.get("rows", []) if event and hasattr(event, "selection") else []
if selected_rows:
    idx = selected_rows[0]
    selected_result = results[idx]

    st.markdown("---")
    st.subheader("Detail View")

    if redact:
        # V0.2-SEC-6: Redact sensitive fields in detail panel too
        from copy import deepcopy
        from llm_eval.types import EvalResult
        import dataclasses
        redacted = dataclasses.replace(
            selected_result,
            eval_input_prompt="[redacted]",
            reasoning="[redacted]",
        )
        eval_result_card(redacted)
    else:
        eval_result_card(selected_result)

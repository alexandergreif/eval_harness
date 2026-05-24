"""
Reusable Streamlit widget components for the Eval Workbench UI.

UX-must-have-10: All shared widget code lives here. Pages call these helpers —
no duplicate widget code across pages.

V0.2-SEC-11: error_panel() uses str(e) only — never repr(e) or traceback.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from llm_eval.types import EvalDimensions, EvalResult


def setup_guard() -> None:
    """UX-must-have-3: Show warning and stop if api_key or judge_bot_id missing.

    Call at the top of Run Eval, Golden Datasets, History, Charts pages.
    """
    import streamlit as st
    from llm_eval_ui.state import effective_api_key

    settings = st.session_state.get("settings")
    if settings is None:
        st.warning("Setup required — go to Configuration")
        st.stop()
        return

    api_key = effective_api_key(settings)
    if not api_key or not settings.judge_bot_id:
        st.warning(
            "Setup required — go to Configuration and set your API key and Judge Bot ID."
        )
        st.stop()


def error_panel(e: Exception) -> None:
    """V0.2-SEC-11: Display error using str(e) only — never repr or traceback."""
    import streamlit as st
    st.error(f"{type(e).__name__}: {e}")


def pass_fail_badge(passed: bool) -> None:
    """UX-must-have-5: PASS/FAIL rendered as text+color, never color alone."""
    import streamlit as st
    if passed:
        st.success("PASSED")
    else:
        st.error("FAILED")


def dimension_metrics(dims: "EvalDimensions") -> None:
    """UX-must-have-6: Render 3-column dimension metrics (accuracy, consistency, task_success)."""
    import streamlit as st
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Accuracy", f"{dims.accuracy:.0%}")
    with col2:
        st.metric("Consistency", f"{dims.consistency:.0%}")
    with col3:
        st.metric("Task Success", f"{dims.task_success:.0%}")
    st.caption(f"Hallucination Risk: **{dims.hallucination_risk.value.upper()}**")


def eval_result_card(result: "EvalResult") -> None:
    """UX-must-have-6: Render full eval result card.

    Layout:
      - 5-column top strip: badge, score-bar, model, mode, cost
      - 3-column dimensions (st.metric) — only for judge mode
      - reasoning in st.expander (collapsed by default)
    """
    import streamlit as st

    # 5-column top strip
    c1, c2, c3, c4, c5 = st.columns([1, 2, 2, 1, 1])
    with c1:
        pass_fail_badge(result.passed)
    with c2:
        st.progress(result.score, text=f"Score: {result.score:.2f}")
    with c3:
        st.caption(f"Model: **{result.model or 'unknown'}**")
    with c4:
        st.caption(f"Mode: **{result.mode.value}**")
    with c5:
        st.caption(f"Cost: **${result.cost_usd:.4f}**")

    # Dimensions (judge mode only)
    if result.dimensions is not None:
        st.markdown("---")
        dimension_metrics(result.dimensions)

    # Reasoning expander
    with st.expander("Reasoning / Details", expanded=False):
        if result.mode.value == "golden":
            # For golden mode, reasoning is JSON — try to parse and display nicely
            import json
            try:
                cases = json.loads(result.reasoning)
                for i, case in enumerate(cases):
                    st.markdown(f"**Case {i+1}** — Strategy: `{case.get('strategy', '?')}` — Score: `{case.get('score', 0):.3f}`")
                    st.text(f"Input: {case.get('input', '')}")
                    st.text(f"Expected: {case.get('expected_output', '')}")
                    st.text(f"Actual: {case.get('actual_output', '')}")
                    st.caption(case.get("reasoning", ""))
                    st.markdown("---")
            except (ValueError, TypeError):
                st.text(result.reasoning)
        else:
            st.write(result.reasoning or "_No reasoning returned._")

    # Metadata
    st.caption(
        f"ID: `{result.id}` | Timestamp: `{result.timestamp}` | "
        f"Threshold: {result.threshold}"
    )

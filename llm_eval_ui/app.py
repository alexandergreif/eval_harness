"""
Eval Workbench — Streamlit entry point.

Launch:
    streamlit run llm_eval_ui/app.py --server.address localhost --server.port 8501

Security note (V0.2-SEC-2, V0.2-SEC-9):
    This UI is designed for single-user localhost use ONLY. It has no authentication,
    no CSRF protection, and no session isolation. Do not expose it on a network interface.
    On shared machines, any user can access the UI at localhost:8501.

First-run notice (V0.2-SEC-5):
    Golden mode requires sentence-transformers and PyTorch (~600MB total).
    On first use, the embedding model (~80MB) is downloaded from huggingface.co
    and cached locally in ~/.cache/torch/sentence_transformers/.
"""
from __future__ import annotations

import streamlit as st

from llm_eval_ui.state import init_session_state

st.set_page_config(
    page_title="Eval Workbench",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("Eval Workbench")
    st.caption("LLM Evaluation Pipeline — V0.2")

    # Connection status indicator
    status = st.session_state.get("connection_status", "untested")
    status_icons = {
        "connected": ("Connected", "green"),
        "disconnected": ("Disconnected", "red"),
        "untested": ("Not tested", "gray"),
    }
    label, color = status_icons.get(status, ("Unknown", "gray"))
    st.markdown(f"**API Status:** :{color}[{label}]")

    st.markdown("---")
    st.caption(
        "**Navigation:** Use the pages in the sidebar to configure settings, "
        "run evaluations, manage datasets, and view history and charts."
    )

# ---------------------------------------------------------------------------
# Main page — landing/overview
# ---------------------------------------------------------------------------

st.title("Eval Workbench")
st.markdown(
    """
    Welcome to the **LLM Eval Workbench** — a local tool for evaluating LLM outputs
    using the Blockbrain Cortex API.

    **Pages:**
    - **Configuration** — Set API key, Judge Bot ID, and connection settings
    - **Run Eval** — Evaluate a single prompt/output pair (Judge or Golden mode)
    - **Golden Datasets** — Upload and manage golden datasets for Golden mode
    - **History** — Browse all past evaluations with optional PII redaction
    - **Charts** — Score trends, pass rates, and cost over time

    **Security note:** This UI is for single-user localhost use only.
    """
)

st.info(
    "Golden mode requires sentence-transformers and PyTorch (~600MB total). "
    "On first use, the embedding model (~80MB) is downloaded from huggingface.co "
    "and cached in ~/.cache/torch/sentence_transformers/."
)

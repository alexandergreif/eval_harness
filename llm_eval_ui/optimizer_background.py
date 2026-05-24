"""Background-thread launcher for ParetoOptimizer runs.

Streamlit's execution model is per-script-rerun, so long-running optimizations
must execute off-thread. We store progress in RunHandle (stored in session_state)
and poll with st.rerun().

UX HIGH-3 requirements applied:
  - Replace manual Refresh button with st.status(state='running') + time.sleep(3) +
    st.rerun() auto-polling.
  - Extend RunHandle with progress_lines, current_iter, total_iter, cumulative_cb,
    cancel_event: threading.Event.
  - Stop button sets cancel_event (fulfills GAP-2 graceful abort).
  - error_category: str | None for user-facing error classification (UX MEDIUM-7).
"""
from __future__ import annotations

import threading
import traceback
from dataclasses import dataclass, field

from llm_eval.optimizer.pareto import ParetoOptimizer
from llm_eval.optimizer.types import OptimizationRun


# ---------------------------------------------------------------------------
# RunHandle (UX HIGH-3 extended)
# ---------------------------------------------------------------------------

@dataclass
class RunHandle:
    """Thread handle + live progress state for a running ParetoOptimizer.

    Fields:
        thread: The background thread running the optimizer.
        result: Populated on successful completion.
        error: Traceback string if the optimizer raised an exception.
        cancel_event: Set this to request graceful abort (GAP-2).
        progress_lines: Append-only log of human-readable progress messages.
        current_iter: Last completed iteration number (0 = not started).
        total_iter: Expected total iterations (from ParetoOptimizer.max_iter).
        cumulative_cb: Running total of CB spent so far.
        error_category: Brief classification for user-facing error copy (UX MEDIUM-7).
    """

    thread: threading.Thread
    result: OptimizationRun | None = None
    error: str | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)
    progress_lines: list[str] = field(default_factory=list)
    current_iter: int = 0
    total_iter: int = 0
    cumulative_cb: int = 0
    error_category: str | None = None  # UX MEDIUM-7: "network" | "config" | "unknown"


# ---------------------------------------------------------------------------
# Error classifier (UX MEDIUM-7)
# ---------------------------------------------------------------------------

def _classify_error(tb: str) -> str:
    """Map a traceback string to a brief category for user-facing copy."""
    tb_lower = tb.lower()
    if "connectionerror" in tb_lower or "timeout" in tb_lower or "network" in tb_lower:
        return "network"
    if "configurationerror" in tb_lower or "api_key" in tb_lower or "unauthorized" in tb_lower:
        return "config"
    return "unknown"


_ERROR_COPY: dict[str, str] = {
    "network": (
        "The optimizer lost connection to Blockbrain. "
        "Check your network and API base URL, then try again."
    ),
    "config": (
        "Authentication failed. Verify your API key and bot IDs in the Settings page."
    ),
    "unknown": (
        "An unexpected error occurred. See the error details below."
    ),
}


def error_user_copy(handle: RunHandle) -> str:
    """Return a user-facing error message based on handle.error_category."""
    cat = handle.error_category or "unknown"
    return _ERROR_COPY.get(cat, _ERROR_COPY["unknown"])


# ---------------------------------------------------------------------------
# Launcher
# ---------------------------------------------------------------------------

def launch_optimizer(
    optimizer: ParetoOptimizer,
    baseline: str,
) -> RunHandle:
    """Start the optimizer in a background daemon thread.

    The RunHandle's cancel_event is injected into the ParetoOptimizer so
    that setting it from the UI triggers a graceful ABORTED stop.

    Args:
        optimizer: Configured ParetoOptimizer instance.
        baseline: The baseline text to optimize.

    Returns:
        RunHandle with a running thread. Store in st.session_state.
    """
    handle = RunHandle(
        thread=None,  # type: ignore[arg-type] — set below before t.start()
        total_iter=optimizer.max_iter,
    )

    # Inject the cancel_event into the optimizer (GAP-2)
    optimizer.cancel_event = handle.cancel_event

    def _target() -> None:
        try:
            handle.progress_lines.append("Starting baseline evaluation…")
            result = optimizer.optimize(baseline)
            handle.result = result
            handle.cumulative_cb = result.total_cb_spent
            handle.current_iter = len(result.history)
            handle.progress_lines.append(
                f"Done — {result.reason_for_stop.value}. "
                f"CB spent: {result.total_cb_spent:,}"
            )
        except Exception:
            tb = traceback.format_exc()
            handle.error = tb
            handle.error_category = _classify_error(tb)
            handle.progress_lines.append(f"ERROR: {handle.error_category}")

    t = threading.Thread(target=_target, daemon=True, name="pareto-optimizer")
    handle.thread = t
    t.start()
    return handle


# ---------------------------------------------------------------------------
# Polling helpers
# ---------------------------------------------------------------------------

def is_done(handle: RunHandle) -> bool:
    """Return True if the optimizer thread has finished (success or error)."""
    return not handle.thread.is_alive()

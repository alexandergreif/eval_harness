"""Plotly Pareto-scatter, diff view, and failure-badge helpers for the optimizer pages.

Kept outside llm_eval_ui/pages/ to avoid Streamlit auto-routing.

UX specialist findings applied:
  - UX HIGH-2: Drop size-as-variance. Use px.colors.qualitative.Set2 (discrete,
    colorblind-safe) over Viridis. Add ±0.5% jitter. Add cluster-warning.
    Display variance as separate st.metric.
  - UX MEDIUM-4: Diff view — radio toggle between unified diff and side-by-side
    st.columns(2). Default side-by-side when baseline < 2000 chars.
  - UX MEDIUM-6: Failure-reason badge helper extracted from 6_Prompt_Optimizer.py
    (SECONDARY-FIX 5) so it is unit-testable without launching Streamlit.
"""
from __future__ import annotations

import difflib
import random

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from llm_eval.optimizer.types import OptimizationRun


# ---------------------------------------------------------------------------
# Pareto scatter (UX HIGH-2)
# ---------------------------------------------------------------------------

def render_pareto_scatter(run: OptimizationRun) -> None:
    """Render a Plotly scatter of (cost, score) using Set2 discrete colors.

    UX HIGH-2 requirements:
    - DROP size-as-variance encoding (all markers same size)
    - Use px.colors.qualitative.Set2 (discrete, colorblind-safe)
    - Add ±0.5% jitter to both axes to separate overlapping points
    - Add cluster-warning when many points are very close
    - Variance is displayed separately via st.metric (not as marker size)
    """
    _rng = random.Random(42)  # deterministic jitter

    def _jitter(v: float, scale: float) -> float:
        return v + _rng.uniform(-scale, scale) * v * 0.005

    points_x: list[float] = [_jitter(run.baseline.cost, 1)]
    points_y: list[float] = [_jitter(run.baseline.score, 1)]
    labels: list[str] = ["baseline"]
    strategy_group: list[str] = ["baseline"]

    for log in run.history:
        for v in log.variants:
            points_x.append(_jitter(v.cost, 1))
            points_y.append(_jitter(v.score, 1))
            labels.append(f"iter{v.iter}/{v.strategy or '?'}")
            strategy_group.append(v.strategy or "unknown")

    # UX HIGH-2: Use Set2 discrete color palette
    color_seq = px.colors.qualitative.Set2

    fig = go.Figure()

    # All variant points
    fig.add_trace(go.Scatter(
        x=points_x,
        y=points_y,
        mode="markers+text",
        marker=dict(
            size=12,  # uniform size — no size-as-variance encoding
            color=[color_seq[i % len(color_seq)] for i in range(len(points_x))],
        ),
        text=labels,
        textposition="top center",
        name="variants",
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Cost: %{x:.0f} CB<br>"
            "Score: %{y:.3f}<extra></extra>"
        ),
    ))

    # Mark baseline
    fig.add_trace(go.Scatter(
        x=[run.baseline.cost],
        y=[run.baseline.score],
        mode="markers",
        marker=dict(size=18, symbol="diamond", color="crimson"),
        name="baseline",
        hovertemplate="Baseline<br>Cost: %{x:.0f} CB<br>Score: %{y:.3f}<extra></extra>",
    ))

    # Mark best
    fig.add_trace(go.Scatter(
        x=[run.best.cost],
        y=[run.best.score],
        mode="markers",
        marker=dict(size=20, symbol="star", color="gold"),
        name="best",
        hovertemplate="Best<br>Cost: %{x:.0f} CB<br>Score: %{y:.3f}<extra></extra>",
    ))

    fig.update_layout(
        xaxis_title="Compute Blocks (estimated)",
        yaxis_title="Quality score",
        title=f"Pareto trace — {run.savings_pct:.1f}% CB savings",
        height=500,
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig, use_container_width=True)

    # UX HIGH-2: cluster-warning
    _maybe_cluster_warning(points_x, points_y)

    # UX HIGH-2: variance displayed as separate st.metric (not as marker size)
    variances = [v.variance for log in run.history for v in log.variants if hasattr(v, "variance")]
    if variances:
        avg_variance = sum(variances) / len(variances)
        col1, col2, col3 = st.columns(3)
        col1.metric("Mean score variance", f"{avg_variance:.4f}")
        col2.metric("CB savings", f"{run.savings_pct:.1f}%")
        col3.metric("Quality delta", f"{run.quality_delta:+.3f}")
    else:
        col1, col2 = st.columns(2)
        col1.metric("CB savings", f"{run.savings_pct:.1f}%")
        col2.metric("Quality delta", f"{run.quality_delta:+.3f}")


def _maybe_cluster_warning(xs: list[float], ys: list[float]) -> None:
    """UX HIGH-2: warn when many points cluster within 5% of each other."""
    if len(xs) < 3:
        return
    x_range = max(xs) - min(xs) if len(xs) > 1 else 1
    y_range = max(ys) - min(ys) if len(ys) > 1 else 1
    threshold_x = x_range * 0.05
    threshold_y = y_range * 0.05
    clustered = 0
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if abs(xs[i] - xs[j]) < threshold_x and abs(ys[i] - ys[j]) < threshold_y:
                clustered += 1
    if clustered > len(xs):
        st.caption(
            f"Note: {clustered} point-pairs are within 5% of each other — "
            "jitter applied for visibility. Values are distinct."
        )


# ---------------------------------------------------------------------------
# Diff view (UX MEDIUM-4)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Failure-badge helpers (SECONDARY-FIX 5, UX MEDIUM-6)
# ---------------------------------------------------------------------------

# Mapping from FailureReason enum value (string) to (label_tag, emoji).
# All 6 FailureReason values are represented.
_FAILURE_REASON_BADGE: dict[str, tuple[str, str]] = {
    "agent_low_quality": ("[QUALITY]", "\U0001f4c9"),   # AGENT_LOW_QUALITY
    "judge_unknown":     ("[UNKNOWN]", "❓"),        # JUDGE_UNKNOWN
    "network":           ("[NET]",     "\U0001f310"),    # NETWORK
    "timeout":           ("[TIMEOUT]", "⏱"),        # TIMEOUT
    "bad_spec":          ("[SPEC]",    "⚠️"),  # BAD_SPEC
    "min_info_density":  ("[DENSITY]", "⚠️"),  # MIN_INFO_DENSITY
}


def failure_badge(reason_value: str) -> str:
    """Return a text badge with label and emoji for a FailureReason value.

    SECONDARY-FIX 5: Extracted from 6_Prompt_Optimizer.py so it is unit-testable
    without launching Streamlit.

    Args:
        reason_value: A FailureReason enum .value string (e.g. 'timeout', 'network').

    Returns:
        A string like '[TIMEOUT] ⏱' — label tag followed by emoji.
    """
    key = reason_value.lower()
    label, emoji = _FAILURE_REASON_BADGE.get(key, ("[ERR]", "❌"))
    return f"{label} {emoji}"


def failure_badge_legend() -> list[tuple[str, str, str]]:
    """Return all 6 (reason_value, label, emoji) entries for documentation or UI legend.

    Returns:
        List of (reason_value, label_tag, emoji) tuples — all 6 FailureReason values.
    """
    return [
        (reason, label, emoji)
        for reason, (label, emoji) in _FAILURE_REASON_BADGE.items()
    ]


def render_diff(baseline: str, best: str) -> None:
    """Render a diff between baseline and best.

    UX MEDIUM-4: radio toggle between unified diff and side-by-side.
    Default side-by-side when baseline < 2000 chars.
    """
    default_mode = "Side-by-side" if len(baseline) < 2000 else "Unified diff"
    mode = st.radio(
        "Diff view",
        ["Side-by-side", "Unified diff"],
        index=0 if default_mode == "Side-by-side" else 1,
        horizontal=True,
        key="diff_view_mode",
    )

    if mode == "Side-by-side":
        col_left, col_right = st.columns(2)
        with col_left:
            st.caption("Baseline")
            st.code(baseline or "(empty)", language="text")
        with col_right:
            st.caption("Best")
            st.code(best or "(empty)", language="text")
    else:
        diff = "\n".join(difflib.unified_diff(
            baseline.splitlines(),
            best.splitlines(),
            fromfile="baseline",
            tofile="best",
            lineterm="",
        ))
        st.code(diff or "(no textual difference)", language="diff")

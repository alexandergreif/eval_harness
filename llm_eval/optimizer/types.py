"""Data types for the optimizer package.

All types are frozen dataclasses where possible. The OptimizationRun
exposes derived properties (savings_pct, quality_delta) as convenience.

Phase R additions (merged at implementation time, not retrofit):
- EvalScore: harness return type (DEC-10, M1, M8)
- FailureReason: structured enum for failure kinds (M4, M5)
- StopReason.EVAL_LIKELY_BROKEN: stops when judge is unreliable (M4)
- Variant.variance: cost_variance from EvalScore (M8)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class StopReason(str, Enum):
    CONVERGED = "converged"
    BUDGET_EXHAUSTED = "budget_exhausted"
    MAX_ITER = "max_iter"
    QUALITY_THRESHOLD_UNREACHABLE = "quality_threshold_unreachable"
    ALL_VARIANTS_FAILED = "all_variants_failed"
    CRASHED = "crashed"
    ABORTED = "aborted"
    EVAL_LIKELY_BROKEN = "eval_likely_broken"  # Phase R.2 (M4)


class FailureReason(str, Enum):
    """Structured reason for a per-variant failure in IterationLog.failures."""
    AGENT_LOW_QUALITY = "agent_low_quality"
    JUDGE_UNKNOWN = "judge_unknown"
    NETWORK = "network"
    TIMEOUT = "timeout"
    BAD_SPEC = "bad_spec"
    MIN_INFO_DENSITY = "min_info_density"


@dataclass(frozen=True)
class Variant:
    """A single point in (quality, cost) space."""
    text: str
    score: float          # 0.0 - 1.0
    cost: int             # CB
    strategy: str | None  # None for the baseline
    iter: int             # 0 for baseline, 1..N for produced variants
    variance: float = 0.0  # Phase R.1 (M8) — propagated from EvalScore.cost_variance


@dataclass
class IterationLog:
    """Record of one outer iteration."""
    iter: int
    variants: list[Variant]
    failures: list[tuple[str, FailureReason]]  # (strategy_name, reason) — Phase R.2
    new_best_text: str                          # text selected as best after this iter


@dataclass
class OptimizationRun:
    """Full result of one optimize() call."""
    baseline: Variant
    best: Variant
    history: list[IterationLog]
    reason_for_stop: StopReason
    total_cb_spent: int

    @property
    def savings_pct(self) -> float:
        if self.baseline.cost == 0:
            return 0.0
        return 100.0 * (self.baseline.cost - self.best.cost) / self.baseline.cost

    @property
    def quality_delta(self) -> float:
        return self.best.score - self.baseline.score


@dataclass(frozen=True)
class EvalScore:
    """Harness return type — mirrors inspect_ai.scorer.Score field names
    for future interop (DEC-10), plus cb_cost / cost_variance domain extensions.

    value=None signals abstention (all judges returned Unknown).
    Pareto sort key in ParetoOptimizer remains (value, cb_cost).
    """
    value: float | None
    cb_cost: int
    cost_variance: float = 0.0
    answer: str | None = None
    explanation: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

"""Tests for ParetoOptimizer (Phases 7.1–7.3)."""
import threading
from unittest.mock import MagicMock

import pytest

from llm_eval.optimizer.pareto import ParetoOptimizer
from llm_eval.optimizer.strategies import CompressMarkup
from llm_eval.optimizer.types import StopReason


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

class _Harness:
    """Programmable test harness. Maps candidate text → (score, cost)."""

    def __init__(self, table: dict[str, tuple[float, int]]):
        self.table = table
        self.calls: list[str] = []

    def evaluate(self, candidate: str) -> tuple[float, int]:
        self.calls.append(candidate)
        return self.table[candidate]


class _ScriptedStrategy:
    """A strategy that returns a hard-coded mapping baseline_text → variant_text."""

    def __init__(self, name: str, table: dict[str, str]):
        self.name = name
        self.deterministic = True
        self.table = table

    def apply(self, text: str, llm=None) -> str:
        return self.table.get(text, text)


# ---------------------------------------------------------------------------
# Task 7.1 — Baseline only (max_iter=0)
# ---------------------------------------------------------------------------

def test_baseline_only_when_max_iter_zero():
    """max_iter=0 → returns baseline as best with MAX_ITER stop reason."""
    h = _Harness({"orig": (0.9, 100)})
    opt = ParetoOptimizer(
        harness=h,
        strategies=[CompressMarkup()],
        cost_estimator=MagicMock(),
        threshold=0.7,
        max_iter=0,
        cb_budget=10_000,
        concurrency=1,
    )
    run = opt.optimize("orig")
    assert run.baseline.text == "orig"
    assert run.best.text == "orig"
    assert run.reason_for_stop == StopReason.MAX_ITER
    assert run.history == []


# ---------------------------------------------------------------------------
# Task 7.2 — Full loop: parallel sampling, Pareto filter, convergence
# ---------------------------------------------------------------------------

def test_single_iter_picks_min_cost_above_threshold():
    """One iteration picks the cheapest variant above the quality threshold."""
    h = _Harness({
        "orig":      (0.9, 100),
        "shorter_a": (0.85, 60),   # passes threshold, cheapest
        "shorter_b": (0.92, 80),   # passes threshold, on front but costlier
        "shorter_c": (0.60, 50),   # below threshold — must be dropped
    })
    strats = [
        _ScriptedStrategy("a", {"orig": "shorter_a"}),
        _ScriptedStrategy("b", {"orig": "shorter_b"}),
        _ScriptedStrategy("c", {"orig": "shorter_c"}),
    ]
    opt = ParetoOptimizer(
        harness=h,
        strategies=strats,
        cost_estimator=None,
        threshold=0.8,
        max_iter=1,
        cb_budget=100_000,
        concurrency=3,
    )
    run = opt.optimize("orig")
    assert run.best.text == "shorter_a"
    assert run.best.cost == 60
    assert run.best.strategy == "a"
    assert run.reason_for_stop == StopReason.MAX_ITER  # ran 1 of 1


def test_converges_when_no_strategy_improves_cost():
    """All strategies are no-ops → Pareto front unchanged → CONVERGED."""
    h = _Harness({"orig": (0.9, 100)})
    strats = [_ScriptedStrategy("a", {})]  # returns "orig" unchanged → no-op
    opt = ParetoOptimizer(
        harness=h,
        strategies=strats,
        cost_estimator=None,
        threshold=0.7,
        max_iter=5,
        cb_budget=100_000,
        concurrency=1,
    )
    run = opt.optimize("orig")
    assert run.best.text == "orig"
    assert run.reason_for_stop == StopReason.CONVERGED


def test_threshold_unreachable_stops_optimization():
    """Baseline already below threshold and no variant reaches it → QUALITY_THRESHOLD_UNREACHABLE."""
    h = _Harness({
        "orig": (0.6, 100),
        "v1":   (0.5, 80),
    })
    strats = [_ScriptedStrategy("a", {"orig": "v1"})]
    opt = ParetoOptimizer(
        harness=h,
        strategies=strats,
        cost_estimator=None,
        threshold=0.9,
        max_iter=3,
        cb_budget=100_000,
        concurrency=1,
    )
    run = opt.optimize("orig")
    assert run.reason_for_stop == StopReason.QUALITY_THRESHOLD_UNREACHABLE


# ---------------------------------------------------------------------------
# Task 7.3 — Budget exhaustion + all-variants-failed stops
# ---------------------------------------------------------------------------

def test_budget_exhausted_stops():
    """Accepting a variant that pushes total_cb_spent >= cb_budget → BUDGET_EXHAUSTED."""
    h = _Harness({
        "orig": (0.9, 50_000),   # baseline near budget
        "v1":   (0.85, 30_000),  # accepting blows the rest
    })
    strats = [_ScriptedStrategy("a", {"orig": "v1"})]
    opt = ParetoOptimizer(
        harness=h,
        strategies=strats,
        cost_estimator=None,
        threshold=0.7,
        max_iter=5,
        cb_budget=70_000,
        concurrency=1,
    )
    run = opt.optimize("orig")
    assert run.reason_for_stop == StopReason.BUDGET_EXHAUSTED


def test_all_strategies_failed_stops():
    """When all strategies raise, the iteration fails → CONVERGED (no improvement)."""

    class _BoomStrategy:
        name = "boom"
        deterministic = True

        def apply(self, text, llm=None):
            raise RuntimeError("boom")

    h = _Harness({"orig": (0.9, 100)})
    opt = ParetoOptimizer(
        harness=h,
        strategies=[_BoomStrategy()],
        cost_estimator=None,
        threshold=0.7,
        max_iter=3,
        cb_budget=10_000,
        concurrency=1,
    )
    run = opt.optimize("orig")
    # No variants succeeded → Pareto front is [baseline] → new_best.cost == best.cost → CONVERGED
    assert run.reason_for_stop == StopReason.CONVERGED
    assert run.history[0].failures == [("boom", "RuntimeError")]


def test_cancel_event_stops_loop():
    """Setting cancel_event between iterations causes ABORTED stop reason."""
    cancel = threading.Event()

    call_count = 0

    class _CountingHarness:
        def evaluate(self, candidate: str) -> tuple[float, int]:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # After baseline, set the cancel event
                cancel.set()
            return (0.9, 100 - call_count * 10)

    strats = [_ScriptedStrategy("a", {"orig": "shorter"})]
    opt = ParetoOptimizer(
        harness=_CountingHarness(),
        strategies=strats,
        cost_estimator=None,
        threshold=0.7,
        max_iter=5,
        cb_budget=100_000,
        concurrency=1,
        cancel_event=cancel,
    )
    run = opt.optimize("orig")
    assert run.reason_for_stop == StopReason.ABORTED

"""Tests for ParetoOptimizer (Phases 7.1–7.3)."""
import threading
from unittest.mock import MagicMock

import pytest

from llm_eval.optimizer.pareto import ParetoOptimizer
from llm_eval.optimizer.strategies import CompressMarkup
from llm_eval.optimizer.types import EvalScore, FailureReason, StopReason


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

class _Harness:
    """Programmable test harness. Maps candidate text → EvalScore."""

    def __init__(self, table: dict[str, tuple[float, int]]):
        self.table = table
        self.calls: list[str] = []

    def evaluate(self, candidate: str) -> EvalScore:
        self.calls.append(candidate)
        score, cost = self.table[candidate]
        return EvalScore(value=score, cb_cost=cost)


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
    assert len(run.history[0].failures) == 1
    strat_name, reason = run.history[0].failures[0]
    assert strat_name == "boom"
    assert reason == FailureReason.NETWORK


def test_cancel_event_stops_loop():
    """Setting cancel_event between iterations causes ABORTED stop reason."""
    cancel = threading.Event()

    call_count = 0

    class _CountingHarness:
        def evaluate(self, candidate: str) -> EvalScore:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # After baseline, set the cancel event
                cancel.set()
            return EvalScore(value=0.9, cb_cost=100 - call_count * 10)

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


# ---------------------------------------------------------------------------
# GAP-FIX 1 — Broken-eval guard (baseline abstention + variant abstention)
# ---------------------------------------------------------------------------

def test_broken_eval_baseline_returns_eval_likely_broken():
    """GAP-FIX 1a: baseline EvalScore(value=None) → EVAL_LIKELY_BROKEN, no history."""

    class _AbstainHarness:
        """Returns None-value EvalScore on every call (all judges abstained)."""
        def evaluate(self, candidate: str) -> EvalScore:
            return EvalScore(
                value=None,
                cb_cost=0,
                metadata={"unknown_count": 9, "n_runs": 0},
            )

    opt = ParetoOptimizer(
        harness=_AbstainHarness(),
        strategies=[CompressMarkup()],
        cost_estimator=None,
        threshold=0.7,
        max_iter=5,
        cb_budget=100_000,
        concurrency=1,
    )
    run = opt.optimize("some baseline text")
    assert run.reason_for_stop == StopReason.EVAL_LIKELY_BROKEN
    assert run.history == [], "No iteration history should be produced when baseline is broken"


def test_none_value_variant_recorded_as_judge_unknown_failure():
    """GAP-FIX 1e: variant with EvalScore(value=None) → FailureReason.JUDGE_UNKNOWN in IterationLog."""

    class _SelectiveHarness:
        """Returns None for 'broken_variant', normal score for baseline and others."""
        def evaluate(self, candidate: str) -> EvalScore:
            if candidate == "broken_variant":
                return EvalScore(value=None, cb_cost=0, metadata={"unknown_count": 1, "n_runs": 1})
            return EvalScore(value=0.9, cb_cost=100)

    strats = [
        _ScriptedStrategy("good", {"orig": "orig"}),      # no-op (returns same text)
        _ScriptedStrategy("broken", {"orig": "broken_variant"}),
    ]
    opt = ParetoOptimizer(
        harness=_SelectiveHarness(),
        strategies=strats,
        cost_estimator=None,
        threshold=0.7,
        max_iter=1,
        cb_budget=100_000,
        concurrency=2,
    )
    run = opt.optimize("orig")
    assert len(run.history) == 1
    log = run.history[0]
    # The broken variant must NOT appear in variants (filtered out)
    variant_texts = [v.text for v in log.variants]
    assert "broken_variant" not in variant_texts, (
        "A None-value variant should be dropped from the Pareto candidates"
    )
    # It must appear in failures as JUDGE_UNKNOWN
    failure_reasons = [reason for _, reason in log.failures]
    assert FailureReason.JUDGE_UNKNOWN in failure_reasons, (
        f"Expected JUDGE_UNKNOWN in failures, got: {log.failures}"
    )


# ---------------------------------------------------------------------------
# FIND-2 — per_task_timeout must apply to as_completed iterator, not fut.result()
# ---------------------------------------------------------------------------

def test_timeout_exception_recorded_as_timeout_reason():
    """FIND-4: A strategy whose apply() raises concurrent.futures.TimeoutError must
    record FailureReason.TIMEOUT, not FailureReason.NETWORK."""
    import concurrent.futures

    class _TimeoutStrategy:
        name = "timeout_strat"
        deterministic = True

        def apply(self, text, llm=None):
            raise concurrent.futures.TimeoutError("simulated timeout")

    h = _Harness({"orig": (0.9, 100)})
    opt = ParetoOptimizer(
        harness=h,
        strategies=[_TimeoutStrategy()],
        cost_estimator=None,
        threshold=0.7,
        max_iter=1,
        cb_budget=10_000,
        concurrency=1,
    )
    run = opt.optimize("orig")

    assert len(run.history) == 1
    log = run.history[0]
    assert len(log.failures) == 1
    strat_name, reason = log.failures[0]
    assert strat_name == "timeout_strat"
    assert reason == FailureReason.TIMEOUT, (
        f"Expected TIMEOUT for concurrent.futures.TimeoutError, got: {reason}"
    )


def test_per_task_timeout_kills_hung_strategy():
    """FIND-2: A strategy that sleeps longer than per_task_timeout must be
    recorded as TIMEOUT failure and optimize() must return in ~timeout seconds,
    not in the strategy's sleep duration."""
    import time

    class _HungStrategy:
        name = "hung"
        deterministic = True

        def apply(self, text, llm=None):
            time.sleep(5)  # far longer than per_task_timeout
            return text + "-modified"

    h = _Harness({"orig": (0.9, 100)})
    opt = ParetoOptimizer(
        harness=h,
        strategies=[_HungStrategy()],
        cost_estimator=None,
        threshold=0.7,
        max_iter=1,
        cb_budget=100_000,
        concurrency=1,
        per_task_timeout=0.5,  # 500ms — should expire before the 5s sleep
    )

    start = time.monotonic()
    run = opt.optimize("orig")
    elapsed = time.monotonic() - start

    # Must finish well before the 5s sleep duration
    assert elapsed < 3.0, f"optimize() took {elapsed:.2f}s — timeout not enforced"

    # The hung strategy must be recorded as a TIMEOUT failure
    assert len(run.history) == 1, "Expected exactly one iteration log"
    log = run.history[0]
    failure_reasons = [reason for _, reason in log.failures]
    assert FailureReason.TIMEOUT in failure_reasons, (
        f"Expected TIMEOUT in failures, got: {log.failures}"
    )
    failure_names = [name for name, _ in log.failures]
    assert "hung" in failure_names, f"Expected 'hung' in failure names, got: {failure_names}"


# ---------------------------------------------------------------------------
# W-2 — optimize() M6 sweep prelude (Spec §5.1 Step 0 + §5.6)
# ---------------------------------------------------------------------------

class TestOptimizeSweepPrelude:
    """W-2: ParetoOptimizer.optimize() calls sweep at start when sweep client is configured."""

    def test_optimize_calls_sweep_at_start(self) -> None:
        """W-2: When set_sweep_client is called, optimize() invokes sweep_orphaned_scratch_tasks
        before evaluating the baseline (Phase R.7 test snippet)."""
        call_order: list[str] = []

        bb_client = MagicMock()
        bb_client.sweep_orphaned_scratch_tasks.side_effect = (
            lambda **kw: call_order.append("sweep") or 0
        )

        harness = MagicMock()

        def _harness_evaluate(candidate: str) -> EvalScore:
            call_order.append("evaluate")
            return EvalScore(value=0.9, cb_cost=100)

        harness.evaluate.side_effect = _harness_evaluate

        opt = ParetoOptimizer(
            harness=harness,
            strategies=[],
            cost_estimator=MagicMock(),
            max_iter=0,
        )
        opt.set_sweep_client(bb_client, bot_id="bot-sweep")
        opt.optimize("baseline")

        assert "sweep" in call_order, "sweep was not called during optimize()"
        assert "evaluate" in call_order, "harness.evaluate was not called"
        assert call_order.index("sweep") < call_order.index("evaluate"), (
            f"sweep must happen BEFORE evaluate. Order: {call_order}"
        )
        bb_client.sweep_orphaned_scratch_tasks.assert_called_once_with(bot_id="bot-sweep")

    def test_optimize_without_sweep_client_does_not_call_sweep(self) -> None:
        """W-2: Without set_sweep_client(), optimize() does not attempt a sweep."""
        bb_client = MagicMock()

        harness = MagicMock()
        harness.evaluate.return_value = EvalScore(value=0.9, cb_cost=100)

        opt = ParetoOptimizer(
            harness=harness,
            strategies=[],
            cost_estimator=MagicMock(),
            max_iter=0,
        )
        # No set_sweep_client call
        opt.optimize("baseline")

        bb_client.sweep_orphaned_scratch_tasks.assert_not_called()

    def test_set_sweep_client_registers_atexit(self) -> None:
        """W-2: set_sweep_client() registers an atexit hook (verified via atexit module)."""
        import atexit as atexit_mod
        from unittest.mock import patch

        registered_funcs: list = []

        def capture_register(fn, *args, **kwargs):  # type: ignore[no-untyped-def]
            registered_funcs.append(fn)

        bb_client = MagicMock()
        harness = MagicMock()

        opt = ParetoOptimizer(
            harness=harness,
            strategies=[],
            cost_estimator=MagicMock(),
            max_iter=0,
        )

        with patch.object(atexit_mod, "register", side_effect=capture_register):
            opt.set_sweep_client(bb_client, bot_id="bot-atexit")

        assert len(registered_funcs) == 1, (
            f"Expected 1 atexit registration, got {len(registered_funcs)}"
        )

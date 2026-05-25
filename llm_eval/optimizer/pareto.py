"""ParetoOptimizer — parallel-sampling shrink loop with Pareto-front selection.

Algorithm:
  1. Evaluate the baseline prompt to get (score, cost).
  2. Each iteration applies all strategies in parallel (ThreadPoolExecutor).
  3. Variants + current best are filtered to the Pareto front.
  4. The accepted variant with minimum cost becomes the new best.
  5. Stop when: no cost improvement (CONVERGED), budget exhausted
     (BUDGET_EXHAUSTED), quality unreachable (QUALITY_THRESHOLD_UNREACHABLE),
     max iterations reached (MAX_ITER), or cancel_event is set (ABORTED).

GAP-FIX 1: baseline abstention guard + variant None-value filter.
  - If baseline EvalScore.value is None (all judges abstained), stop immediately
    with EVAL_LIKELY_BROKEN.
  - If a variant EvalScore.value is None, drop it from Pareto candidates and
    record it in IterationLog.failures as FailureReason.JUDGE_UNKNOWN.
"""
from __future__ import annotations

import atexit
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import TimeoutError as FuturesTimeoutError
from dataclasses import dataclass, field

from llm_eval.optimizer.front import pareto_front
from llm_eval.optimizer.strategies import ShrinkStrategy
from llm_eval.optimizer.types import (
    EvalScore,
    FailureReason,
    IterationLog,
    OptimizationRun,
    StopReason,
    Variant,
)

log = logging.getLogger(__name__)


def _eval_score_to_variant(
    text: str, score: EvalScore, strategy: str | None, iter: int
) -> Variant:
    """Convert an EvalScore to a Variant (cost=cb_cost, score=value)."""
    return Variant(
        text=text,
        score=score.value,  # type: ignore[arg-type]  # caller guarantees not None
        cost=score.cb_cost,
        strategy=strategy,
        iter=iter,
        variance=score.cost_variance,
    )


def _failure_reason_from_exc(exc: BaseException) -> FailureReason:
    """Classify an exception into a FailureReason.

    Returns TIMEOUT for TimeoutError / FuturesTimeoutError / exceptions
    whose class name contains "Timeout"; returns NETWORK for everything else.
    """
    if isinstance(exc, (TimeoutError, FuturesTimeoutError)):
        return FailureReason.TIMEOUT
    if "Timeout" in type(exc).__name__:
        return FailureReason.TIMEOUT
    return FailureReason.NETWORK


def _failure_reason_from_err_kind(err_kind: str) -> FailureReason:
    """Classify a strategy failure by its exception class name string.

    Used for the '__failed__' sentinel path where the exception was caught
    inside the strategy thread and its type name was recorded as err_kind.
    """
    return FailureReason.TIMEOUT if "Timeout" in err_kind else FailureReason.NETWORK


@dataclass
class ParetoOptimizer:
    """Pareto-front optimizer for system prompts and tool descriptions.

    Args:
        harness: An EvalHarness that scores a candidate text and returns EvalScore.
        strategies: List of ShrinkStrategy instances to apply each iteration.
        cost_estimator: Passed through to harness/strategies (not used directly here).
        threshold: Minimum quality score for a variant to be accepted.
        max_iter: Maximum number of iterations (0 = baseline-only).
        cb_budget: Maximum total CB spend before stopping.
        concurrency: Number of strategies to run in parallel per iteration.
        per_task_timeout: Per-strategy thread timeout in seconds (float).
        shrink_llm: BlockbrainClient for LLM-driven strategies (None = skip LLM strats).
        rng_seed: Unused in v0.3; reserved for future stochastic strategies.
        cancel_event: threading.Event; if set, the loop stops with ABORTED.
    """

    harness: object                         # EvalHarness
    strategies: list[ShrinkStrategy]
    cost_estimator: object                  # threaded through for future use
    threshold: float = 0.7
    max_iter: int = 5
    cb_budget: int = 50_000
    concurrency: int = 5
    per_task_timeout: float = 120.0
    shrink_llm: object | None = None        # BlockbrainClient for LLM strategies
    rng_seed: int | None = None
    cancel_event: threading.Event | None = field(default=None)
    # W-2: M6 sweep support — set via set_sweep_client(), NOT via constructor.
    # init=False prevents these from appearing in __init__ (lesson: private dataclass
    # state should use init=False + setter, not __init__ parameters).
    _sweep_client: object | None = field(default=None, repr=False, init=False)
    _sweep_bot_id: str | None = field(default=None, repr=False, init=False)

    def set_sweep_client(self, bb_client: object, bot_id: str) -> None:
        """Configure the M6 orphan-sweep client.

        When called, this method:
        1. Stores bb_client and bot_id for use in optimize() prelude.
        2. Registers an atexit hook that calls sweep_orphaned_scratch_tasks
           so any crash-stranded eval-opt-* tasks are cleaned up at process exit.

        Design choice (documented per spec §5.6): the atexit hook is registered
        at set_sweep_client() time rather than in optimize(), so it fires even
        if optimize() is never called (e.g., UI page torn down before run starts).
        The hook is best-effort; exceptions are silently suppressed to avoid
        masking the original exit reason.

        Args:
            bb_client: A BlockbrainClient instance (duck-typed; uses .sweep_orphaned_scratch_tasks).
            bot_id: The AUT bot ID to sweep.
        """
        self._sweep_client = bb_client
        self._sweep_bot_id = bot_id

        def _atexit_sweep() -> None:
            try:
                bb_client.sweep_orphaned_scratch_tasks(bot_id=bot_id)  # type: ignore[union-attr]
            except Exception:
                pass  # Best-effort cleanup; never propagate atexit errors.

        atexit.register(_atexit_sweep)

    def optimize(self, baseline: str) -> OptimizationRun:
        """Run the optimization loop and return the full OptimizationRun.

        M6 prelude: if a sweep client is configured (via set_sweep_client), calls
        sweep_orphaned_scratch_tasks at the start to clear any eval-opt-* tasks
        left by previous crashed runs. This prevents stale scratch state from
        influencing the new run.

        Args:
            baseline: The initial (baseline) text to optimize.

        Returns:
            OptimizationRun with baseline, best, history, stop reason, and CB spent.
        """
        # W-2: M6 sweep prelude — remove orphaned scratch tasks before evaluating baseline.
        if self._sweep_client is not None and self._sweep_bot_id is not None:
            try:
                self._sweep_client.sweep_orphaned_scratch_tasks(  # type: ignore[union-attr]
                    bot_id=self._sweep_bot_id
                )
            except Exception:
                pass  # Best-effort; never abort an optimize() run due to sweep failure.

        score0: EvalScore = self.harness.evaluate(baseline)
        total_cb_spent = score0.cb_cost

        # GAP-FIX 1 — Broken-eval baseline guard (Spec §5.1 Step 1 + Phase R.4)
        # When the baseline score is None (all judges abstained), the optimizer
        # cannot make progress — stop immediately with EVAL_LIKELY_BROKEN.
        unknown = score0.metadata.get("unknown_count", 0)
        n_runs = score0.metadata.get("n_runs", 0)
        if score0.value is None or (
            score0.value == 0.0 and n_runs > 0 and unknown * 2 >= n_runs
        ):
            # Build a dummy baseline Variant to satisfy the return type.
            dummy_baseline = Variant(
                text=baseline,
                score=0.0,
                cost=score0.cb_cost,
                strategy=None,
                iter=0,
            )
            return OptimizationRun(
                baseline=dummy_baseline,
                best=dummy_baseline,
                history=[],
                reason_for_stop=StopReason.EVAL_LIKELY_BROKEN,
                total_cb_spent=total_cb_spent,
            )

        best = _eval_score_to_variant(baseline, score0, strategy=None, iter=0)
        history: list[IterationLog] = []

        if self.max_iter == 0:
            return OptimizationRun(
                baseline=best,
                best=best,
                history=history,
                reason_for_stop=StopReason.MAX_ITER,
                total_cb_spent=total_cb_spent,
            )

        baseline_variant = _eval_score_to_variant(baseline, score0, strategy=None, iter=0)

        for it in range(1, self.max_iter + 1):
            # GAP-2: check cancel_event between iterations
            if self.cancel_event is not None and self.cancel_event.is_set():
                return OptimizationRun(
                    baseline=baseline_variant,
                    best=best,
                    history=history,
                    reason_for_stop=StopReason.ABORTED,
                    total_cb_spent=total_cb_spent,
                )

            iter_variants: list[Variant] = []
            failures: list[tuple[str, FailureReason]] = []

            def _run(strategy: ShrinkStrategy) -> object:
                """Run one strategy and return Variant, None (no-op), or failure tuple."""
                try:
                    text = strategy.apply(best.text, llm=self.shrink_llm)
                    if text == best.text:
                        return None  # no-op: strategy produced no change
                    es: EvalScore = self.harness.evaluate(text)
                    return (text, es, strategy.name)
                except Exception as exc:
                    log.warning("strategy %s failed: %r", strategy.name, exc)
                    return ("__failed__", strategy.name, type(exc).__name__)

            executor = ThreadPoolExecutor(max_workers=self.concurrency)
            try:
                futures = {
                    executor.submit(_run, s): s for s in self.strategies
                }
                try:
                    for fut in as_completed(futures, timeout=self.per_task_timeout):
                        try:
                            result = fut.result()
                        except Exception as exc:
                            failures.append((futures[fut].name, _failure_reason_from_exc(exc)))
                            continue

                        if result is None:
                            continue  # no-op strategy

                        if (
                            isinstance(result, tuple)
                            and result
                            and result[0] == "__failed__"
                        ):
                            _, strat_name, err_kind = result
                            failures.append((strat_name, _failure_reason_from_err_kind(err_kind)))
                            continue

                        # Unpack (text, EvalScore, strategy_name)
                        var_text, eval_score, strat_name = result

                        # GAP-FIX 1d — Filter None-value variants (Spec Phase R.4)
                        if eval_score.value is None:
                            log.warning(
                                "strategy %s produced None-value EvalScore (judge abstained) — dropping",
                                strat_name,
                            )
                            failures.append((strat_name, FailureReason.JUDGE_UNKNOWN))
                            total_cb_spent += eval_score.cb_cost
                            continue

                        variant = _eval_score_to_variant(var_text, eval_score, strat_name, it)
                        iter_variants.append(variant)
                        total_cb_spent += eval_score.cb_cost
                except FuturesTimeoutError:
                    # as_completed timed out — mark all not-yet-done futures as TIMEOUT.
                    # Shut down without waiting so hung threads don't block the caller.
                    for fut, strat in futures.items():
                        if not fut.done():
                            failures.append((strat.name, FailureReason.TIMEOUT))
            finally:
                # wait=False: don't block on hung threads; daemon threads will clean up.
                executor.shutdown(wait=False)

            # Pareto filter: include current best so it stays if it still dominates
            candidates = [best, *iter_variants]
            front = pareto_front(candidates)
            accepted = [v for v in front if v.score >= self.threshold]

            if not accepted:
                history.append(
                    IterationLog(
                        iter=it,
                        variants=iter_variants,
                        failures=failures,
                        new_best_text=best.text,
                    )
                )
                return OptimizationRun(
                    baseline=baseline_variant,
                    best=best,
                    history=history,
                    reason_for_stop=StopReason.QUALITY_THRESHOLD_UNREACHABLE,
                    total_cb_spent=total_cb_spent,
                )

            new_best = min(accepted, key=lambda v: v.cost)

            history.append(
                IterationLog(
                    iter=it,
                    variants=iter_variants,
                    failures=failures,
                    new_best_text=new_best.text,
                )
            )

            if new_best.cost >= best.cost:
                # No cost improvement — converged
                return OptimizationRun(
                    baseline=baseline_variant,
                    best=best,
                    history=history,
                    reason_for_stop=StopReason.CONVERGED,
                    total_cb_spent=total_cb_spent,
                )

            best = new_best

            if total_cb_spent >= self.cb_budget:
                return OptimizationRun(
                    baseline=baseline_variant,
                    best=best,
                    history=history,
                    reason_for_stop=StopReason.BUDGET_EXHAUSTED,
                    total_cb_spent=total_cb_spent,
                )

        return OptimizationRun(
            baseline=baseline_variant,
            best=best,
            history=history,
            reason_for_stop=StopReason.MAX_ITER,
            total_cb_spent=total_cb_spent,
        )

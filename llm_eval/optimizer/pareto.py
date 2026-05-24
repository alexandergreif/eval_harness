"""ParetoOptimizer — parallel-sampling shrink loop with Pareto-front selection.

Algorithm:
  1. Evaluate the baseline prompt to get (score, cost).
  2. Each iteration applies all strategies in parallel (ThreadPoolExecutor).
  3. Variants + current best are filtered to the Pareto front.
  4. The accepted variant with minimum cost becomes the new best.
  5. Stop when: no cost improvement (CONVERGED), budget exhausted
     (BUDGET_EXHAUSTED), quality unreachable (QUALITY_THRESHOLD_UNREACHABLE),
     max iterations reached (MAX_ITER), or cancel_event is set (ABORTED).
"""
from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

from llm_eval.optimizer.front import pareto_front
from llm_eval.optimizer.strategies import ShrinkStrategy
from llm_eval.optimizer.types import (
    IterationLog,
    OptimizationRun,
    StopReason,
    Variant,
)

log = logging.getLogger(__name__)


@dataclass
class ParetoOptimizer:
    """Pareto-front optimizer for system prompts and tool descriptions.

    Args:
        harness: An EvalHarness that scores a candidate text (score, cost).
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

    def optimize(self, baseline: str) -> OptimizationRun:
        """Run the optimization loop and return the full OptimizationRun.

        Args:
            baseline: The initial (baseline) text to optimize.

        Returns:
            OptimizationRun with baseline, best, history, stop reason, and CB spent.
        """
        score0, cost0 = self.harness.evaluate(baseline)
        best = Variant(text=baseline, score=score0, cost=cost0, strategy=None, iter=0)
        history: list[IterationLog] = []
        total_cb_spent = cost0

        if self.max_iter == 0:
            return OptimizationRun(
                baseline=best,
                best=best,
                history=history,
                reason_for_stop=StopReason.MAX_ITER,
                total_cb_spent=total_cb_spent,
            )

        baseline_variant = Variant(
            text=baseline, score=score0, cost=cost0, strategy=None, iter=0
        )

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
            failures: list[tuple[str, str]] = []

            def _run(strategy: ShrinkStrategy) -> object:
                """Run one strategy and return Variant, None (no-op), or failure tuple."""
                try:
                    text = strategy.apply(best.text, llm=self.shrink_llm)
                    if text == best.text:
                        return None  # no-op: strategy produced no change
                    s, c = self.harness.evaluate(text)
                    return Variant(
                        text=text,
                        score=s,
                        cost=c,
                        strategy=strategy.name,
                        iter=it,
                    )
                except Exception as exc:
                    log.warning("strategy %s failed: %r", strategy.name, exc)
                    return ("__failed__", strategy.name, type(exc).__name__)

            with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
                futures = {
                    executor.submit(_run, s): s for s in self.strategies
                }
                for fut in as_completed(futures):
                    try:
                        result = fut.result(timeout=self.per_task_timeout)
                    except Exception as exc:
                        failures.append((futures[fut].name, type(exc).__name__))
                        continue

                    if result is None:
                        continue  # no-op strategy
                    if (
                        isinstance(result, tuple)
                        and result
                        and result[0] == "__failed__"
                    ):
                        _, strat_name, err_kind = result
                        failures.append((strat_name, err_kind))
                        continue

                    iter_variants.append(result)  # type: ignore[arg-type]
                    total_cb_spent += result.cost  # type: ignore[union-attr]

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

"""End-to-end integration test for the optimizer pipeline (Phase 11).

Uses a scripted BlockbrainClient-alike that shrinks text by 25% and a
monkeypatched run_eval that always scores 0.9. Verifies that the optimizer
reduces cost and correctly cleans up all scratch agent tasks.
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from llm_eval.optimizer.harness import PromptEvalHarness
from llm_eval.optimizer.pareto import ParetoOptimizer
from llm_eval.optimizer.strategies import default_strategies
from llm_eval.optimizer.types import StopReason
from llm_eval.types import EvalDimensions, EvalMode, EvalResult, HallucinationRisk


# ---------------------------------------------------------------------------
# Scripted BlockbrainClient-alike
# ---------------------------------------------------------------------------

class _ScriptedClient:
    """Pretends to be a BlockbrainClient.

    - create_agent_task: assigns sequential IDs, tracks created prompts.
    - delete_agent_task: records deletions.
    - run_user_input: returns a reply whose length is proportional to the
      variant prompt length — this is the "cost knob".
    - run_shrink_prompt: drops ~25% of the content (simulates LLM shrinking).
    """

    def __init__(self) -> None:
        self.created: list[str] = []  # prompts passed to create_agent_task
        self.deleted: list[str] = []  # task IDs passed to delete_agent_task

    def create_agent_task(self, *, bot_id: str, prompt: str) -> str:
        task_id = f"task-{len(self.created)}"
        self.created.append(prompt)
        return task_id

    def delete_agent_task(self, task_id: str) -> None:
        self.deleted.append(task_id)

    def run_user_input(self, *, bot_id: str, agent_task_id: str, user_input: str) -> MagicMock:
        # Reply length proportional to the last created variant's prompt length.
        prompt_len = len(self.created[-1]) if self.created else 0
        reply = "x" * (prompt_len // 2)
        return MagicMock(
            text=reply,
            model="anthropic-claude-sonnet-4-6",
            raw={},
        )

    def run_shrink_prompt(self, *, instruction: str, content: str) -> str:
        # Drop ~25% of the text (simulate LLM shrinking).
        return content[: max(1, int(len(content) * 0.75))]


# ---------------------------------------------------------------------------
# End-to-end test
# ---------------------------------------------------------------------------

def test_end_to_end_reduces_cost_with_mocked_blockbrain(monkeypatch):
    """Full optimizer loop with a scripted Blockbrain client.

    Verifies:
    - best.cost < baseline.cost (optimization made progress)
    - All scratch tasks are deleted (len(created) == len(deleted))
    - Stop reason is sane (CONVERGED or MAX_ITER)
    """
    bb = _ScriptedClient()

    cost_est = MagicMock()
    cost_est.estimate.side_effect = (
        lambda *, model, prompt_text, completion_text: len(prompt_text) + len(completion_text)
    )
    cost_est.estimate_input_only.side_effect = lambda *, model, text: len(text)

    def _stub_eval(eval_input, config):
        return EvalResult(
            id="r",
            mode=EvalMode.JUDGE,
            score=0.9,
            passed=True,
            dimensions=EvalDimensions(1.0, 1.0, 1.0, HallucinationRisk.LOW),
            reasoning="",
        )

    monkeypatch.setattr("llm_eval.optimizer.harness.run_eval", _stub_eval)

    harness = PromptEvalHarness(
        aut_bot_id="bot-X",
        aut_model="anthropic-claude-sonnet-4-6",
        test_queries=["What are your return policy terms?"],
        judge_config=MagicMock(),
        eval_criteria=["accuracy", "clarity"],
        cost_estimator=cost_est,
        bb_client=bb,
    )

    baseline = "A" * 400  # 400-char baseline prompt

    opt = ParetoOptimizer(
        harness=harness,
        strategies=default_strategies(),
        cost_estimator=None,
        threshold=0.8,
        max_iter=3,
        cb_budget=10_000_000,
        concurrency=5,
        shrink_llm=bb,
    )

    run = opt.optimize(baseline)

    # Optimizer should have found a cheaper variant
    assert run.best.cost < run.baseline.cost, (
        f"Expected cost reduction: baseline={run.baseline.cost}, best={run.best.cost}"
    )

    # All scratch tasks created for variant evaluation must be deleted
    assert len(bb.created) == len(bb.deleted), (
        f"Scratch task leak: created={len(bb.created)}, deleted={len(bb.deleted)}"
    )

    # Stop reason must be sane
    assert run.reason_for_stop in (StopReason.CONVERGED, StopReason.MAX_ITER), (
        f"Unexpected stop reason: {run.reason_for_stop}"
    )

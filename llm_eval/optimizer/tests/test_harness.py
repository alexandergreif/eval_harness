"""Tests for PromptEvalHarness and ToolAuditHarness (Phase 6)."""
from unittest.mock import MagicMock

import pytest

from llm_eval.optimizer.harness import PromptEvalHarness, ToolAuditHarness
from llm_eval.types import EvalDimensions, EvalMode, EvalResult, HallucinationRisk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _StubCostEstimator:
    """Cheap deterministic estimator for tests: 1 CB per char of completion."""

    def estimate(self, *, model: str, prompt_text: str, completion_text: str) -> int:
        return len(completion_text)

    def estimate_input_only(self, *, model: str, text: str) -> int:
        return len(text)


def _stub_run_eval_factory(score: float):
    """Build a run_eval stub that always returns the given score."""
    def stub(eval_input, config):
        return EvalResult(
            id="r1",
            mode=EvalMode.JUDGE,
            score=score,
            passed=score >= 0.7,
            dimensions=EvalDimensions(0.9, 0.9, 0.9, HallucinationRisk.LOW),
            reasoning="ok",
        )
    return stub


# ---------------------------------------------------------------------------
# Phase 6 — PromptEvalHarness
# ---------------------------------------------------------------------------

def test_prompt_harness_creates_scratch_task_then_deletes_in_finally(monkeypatch):
    """create_agent_task is called once; delete_agent_task is called in finally."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-1"
    bb.run_user_input.return_value = MagicMock(
        text="bot reply", model="anthropic-claude-sonnet-4-6", raw={}
    )

    monkeypatch.setattr(
        "llm_eval.optimizer.harness.run_eval",
        _stub_run_eval_factory(0.85),
    )

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="anthropic-claude-sonnet-4-6",
        test_queries=["q1"],
        judge_config=MagicMock(),
        eval_criteria=["clarity"],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
    )
    score, cost = h.evaluate("variant prompt")

    bb.create_agent_task.assert_called_once_with(bot_id="bot-1", prompt="variant prompt")
    bb.delete_agent_task.assert_called_once_with("scratch-1")
    assert score == pytest.approx(0.85)
    assert cost == len("bot reply")


def test_prompt_harness_deletes_task_even_on_eval_failure(monkeypatch):
    """delete_agent_task is always called even when run_eval raises."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-2"
    bb.run_user_input.return_value = MagicMock(text="bot reply", model="m", raw={})

    def _boom(*a, **kw):
        raise RuntimeError("judge exploded")

    monkeypatch.setattr("llm_eval.optimizer.harness.run_eval", _boom)

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
    )
    with pytest.raises(RuntimeError):
        h.evaluate("variant")

    bb.delete_agent_task.assert_called_once_with("scratch-2")


def test_prompt_harness_averages_scores_and_sums_costs(monkeypatch):
    """Multiple queries: score is averaged, cost is summed."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-3"
    bb.run_user_input.side_effect = [
        MagicMock(text="reply1", model="m", raw={}),
        MagicMock(text="reply22", model="m", raw={}),
    ]
    scores_iter = iter([0.7, 0.9])

    def stub(eval_input, config):
        return EvalResult(
            id="r",
            mode=EvalMode.JUDGE,
            score=next(scores_iter),
            passed=True,
            dimensions=EvalDimensions(1, 1, 1, HallucinationRisk.LOW),
            reasoning="",
        )

    monkeypatch.setattr("llm_eval.optimizer.harness.run_eval", stub)

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1", "q2"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
    )
    score, cost = h.evaluate("v")
    assert score == pytest.approx(0.8)
    assert cost == len("reply1") + len("reply22")


# ---------------------------------------------------------------------------
# Phase 6 — ToolAuditHarness
# ---------------------------------------------------------------------------

def test_tool_audit_harness_uses_original_for_fidelity():
    """ToolAuditHarness scores fidelity vs original via run_shrink_prompt."""
    judge = MagicMock()
    judge.run_shrink_prompt.return_value = "0.92"

    h = ToolAuditHarness(
        original_description="A tool to send emails via SMTP.",
        fidelity_judge=judge,
        aut_model="anthropic-claude-sonnet-4-6",
        cost_estimator=_StubCostEstimator(),
    )
    score, cost = h.evaluate("Sends emails via SMTP.")
    assert score == pytest.approx(0.92)
    assert cost == len("Sends emails via SMTP.")

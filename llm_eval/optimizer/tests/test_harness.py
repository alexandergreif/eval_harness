"""Tests for PromptEvalHarness and ToolAuditHarness (Phase 6 + GAP-FIX 2)."""
from unittest.mock import MagicMock

import pytest

from llm_eval.optimizer.harness import (
    PromptEvalHarness,
    ToolAuditHarness,
    _meets_min_info_density,
)
from llm_eval.optimizer.types import EvalScore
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
        runs_per_query=1,  # 1 run per query for a simple cost-equality assertion
    )
    result = h.evaluate("variant prompt")

    bb.create_agent_task.assert_called_once_with(bot_id="bot-1", prompt="variant prompt")
    bb.delete_agent_task.assert_called_once_with("scratch-1")
    assert isinstance(result, EvalScore)
    assert result.value == pytest.approx(0.85)
    assert result.cb_cost == len("bot reply")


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
    """Multiple queries with runs_per_query=1: score is averaged, cost is summed, variance computed, n_runs set."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-3"
    # Use replies of different lengths so per-run costs vary → cost_variance > 0
    bb.run_user_input.side_effect = [
        MagicMock(text="reply1", model="m", raw={}),    # cost = len("reply1")  = 6
        MagicMock(text="reply22", model="m", raw={}),   # cost = len("reply22") = 7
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
        runs_per_query=1,  # 1 run per query: 2 total invocations
    )
    result = h.evaluate("v")
    assert isinstance(result, EvalScore)
    assert result.value == pytest.approx(0.8)
    assert result.cb_cost == len("reply1") + len("reply22")
    # Spec M8: cost_variance = stdev(per-run costs) when len(costs) >= 2
    # costs = [6, 7] → stdev ≈ 0.707
    assert result.cost_variance > 0.0, (
        f"cost_variance must be > 0.0 when per-run costs differ, got {result.cost_variance}"
    )
    # Spec M8: metadata must include n_runs = number of invocations (queries × runs_per_query)
    assert result.metadata.get("n_runs") == 2, (
        f"metadata['n_runs'] must equal total invocations (2), got {result.metadata}"
    )


# ---------------------------------------------------------------------------
# Phase 6 — ToolAuditHarness
# ---------------------------------------------------------------------------

def test_tool_audit_harness_uses_original_for_fidelity():
    """ToolAuditHarness scores fidelity vs original via run_shrink_prompt."""
    judge = MagicMock()
    judge.run_shrink_prompt.return_value = "0.92"

    # Candidate must preserve ≥80% of original's content tokens to reach the judge.
    # Content tokens = 4+ char words minus stopwords.
    original = "alpha beta gamma delta epsilon zeta theta iota kappa lambda"
    candidate = "alpha beta gamma delta epsilon zeta theta iota kappa"  # 9 of 10 = 90%

    h = ToolAuditHarness(
        original_description=original,
        fidelity_judge=judge,
        aut_model="anthropic-claude-sonnet-4-6",
        cost_estimator=_StubCostEstimator(),
    )
    result = h.evaluate(candidate)
    assert isinstance(result, EvalScore)
    assert result.value == pytest.approx(0.92)
    assert result.cb_cost == len(candidate)
    judge.run_shrink_prompt.assert_called_once()


# ---------------------------------------------------------------------------
# GAP-FIX 2 — Minimum info-density guard in ToolAuditHarness (Spec §5.3)
# ---------------------------------------------------------------------------

def test_min_info_density_rejects_empty():
    """GAP-FIX 2a: empty candidate → EvalScore.value==0.0, metadata[failure]==min_info_density, judge NOT called."""
    judge = MagicMock()
    judge.run_shrink_prompt.return_value = "0.95"

    original = "A tool to send emails via SMTP protocol with TLS encryption."
    h = ToolAuditHarness(
        original_description=original,
        fidelity_judge=judge,
        aut_model="m",
        cost_estimator=_StubCostEstimator(),
    )
    result = h.evaluate("")
    assert result.value == 0.0
    assert result.metadata.get("failure") == "min_info_density"
    judge.run_shrink_prompt.assert_not_called()


def test_min_info_density_rejects_content_drop():
    """GAP-FIX 2a: candidate 'does stuff' vs email/SMTP original → rejected, judge NOT called."""
    judge = MagicMock()
    judge.run_shrink_prompt.return_value = "0.95"

    original = "A tool to send emails via SMTP protocol with authentication and TLS encryption."
    candidate = "does stuff"  # almost no content token overlap with original

    h = ToolAuditHarness(
        original_description=original,
        fidelity_judge=judge,
        aut_model="m",
        cost_estimator=_StubCostEstimator(),
    )
    result = h.evaluate(candidate)
    assert result.value == 0.0
    assert result.metadata.get("failure") == "min_info_density"
    judge.run_shrink_prompt.assert_not_called()


def test_min_info_density_accepts_synonym_preserved():
    """GAP-FIX 2a: candidate preserves ≥80% of content → judge IS called."""
    judge = MagicMock()
    judge.run_shrink_prompt.return_value = "0.88"

    # Use explicit content tokens to guarantee 90% overlap
    original = "alpha beta gamma delta epsilon zeta theta iota kappa lambda"
    candidate = "alpha beta gamma delta epsilon zeta theta iota kappa"  # 9 of 10 = 90%

    h = ToolAuditHarness(
        original_description=original,
        fidelity_judge=judge,
        aut_model="m",
        cost_estimator=_StubCostEstimator(),
    )
    result = h.evaluate(candidate)
    assert result.value == pytest.approx(0.88)
    judge.run_shrink_prompt.assert_called_once()


def test_min_info_density_threshold_boundary():
    """GAP-FIX 2d: boundary test using the helper function directly."""
    # Build an original with exactly 10 content tokens (4+ chars, not stopwords)
    # "alpha beta gamma delta epsilon zeta theta iota kappa lambda"
    original = "alpha beta gamma delta epsilon zeta theta iota kappa lambda"
    # Candidate retaining exactly 8 of 10 = 80% → passes (>=0.80)
    candidate_80 = "alpha beta gamma delta epsilon zeta theta iota"
    # Candidate retaining exactly 7 of 10 = 70% < 80% → fails
    candidate_79 = "alpha beta gamma delta epsilon zeta theta"

    assert _meets_min_info_density(original, candidate_80, threshold=0.80) is True, (
        "80% overlap should be accepted (>= threshold)"
    )
    assert _meets_min_info_density(original, candidate_79, threshold=0.80) is False, (
        "70% overlap should be rejected (< threshold)"
    )


# ---------------------------------------------------------------------------
# W-3 — Judge abstain / None score handling (Spec §5.3 M2)
# ---------------------------------------------------------------------------

def _stub_run_eval_with_nones(none_indices: set[int]):
    """Build a run_eval stub that returns score=None for calls at given indices."""
    call_count = [0]

    def stub(eval_input, config):
        idx = call_count[0]
        call_count[0] += 1
        score = None if idx in none_indices else 0.85
        return EvalResult(
            id="r1",
            mode=EvalMode.JUDGE,
            score=score,  # type: ignore[arg-type]
            passed=False if score is None else score >= 0.7,
            dimensions=EvalDimensions(0.9, 0.9, 0.9, HallucinationRisk.LOW),
            reasoning="abstain" if score is None else "ok",
        )
    return stub


def test_prompt_harness_skips_none_scores_and_tracks_unknown_count(monkeypatch):
    """W-3: When run_eval returns score=None (judge abstain), unknown_count is incremented
    and the None is NOT appended to scores. mean() must only see non-None scores.

    With 2 queries, runs_per_query=3 (6 total calls), and calls at index 1 and 4
    returning None, we expect:
      - unknown_count = 2
      - n_runs = 4 (non-None)
      - value = 0.85 (mean of 4 non-None scores)
    """
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-w3"
    bb.run_user_input.return_value = MagicMock(text="reply", model="m", raw={})

    # Call indices 1 and 4 return None; the other 4 return 0.85
    monkeypatch.setattr(
        "llm_eval.optimizer.harness.run_eval",
        _stub_run_eval_with_nones(none_indices={1, 4}),
    )

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1", "q2"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
        runs_per_query=3,
    )
    result = h.evaluate("variant")

    assert result.value == pytest.approx(0.85), (
        f"value should be mean of non-None scores (0.85), got {result.value}"
    )
    assert result.metadata.get("unknown_count") == 2, (
        f"unknown_count should be 2, got {result.metadata}"
    )
    assert result.metadata.get("n_runs") == 4, (
        f"n_runs should be 4 (non-None), got {result.metadata}"
    )


def test_prompt_harness_all_judges_abstained_returns_none_value(monkeypatch):
    """W-3: When ALL run_eval calls return score=None, EvalScore.value is None
    and metadata contains failure='all_judges_abstained'."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-w3b"
    bb.run_user_input.return_value = MagicMock(text="r", model="m", raw={})

    def all_none(eval_input, config):
        return EvalResult(
            id="r1",
            mode=EvalMode.JUDGE,
            score=None,  # type: ignore[arg-type]
            passed=False,
            dimensions=EvalDimensions(0.0, 0.0, 0.0, HallucinationRisk.HIGH),
            reasoning="abstain",
        )

    monkeypatch.setattr("llm_eval.optimizer.harness.run_eval", all_none)

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
        runs_per_query=2,
    )
    result = h.evaluate("variant")

    assert result.value is None, (
        f"When all judges abstain, value must be None, got {result.value}"
    )
    assert result.cb_cost == 0, f"cb_cost must be 0 on all-abstain, got {result.cb_cost}"
    assert result.metadata.get("failure") == "all_judges_abstained", (
        f"metadata['failure'] must be 'all_judges_abstained', got {result.metadata}"
    )
    assert result.metadata.get("unknown_count") == 2, (
        f"unknown_count must equal runs_per_query × queries = 2, got {result.metadata}"
    )
    assert result.metadata.get("n_runs") == 0, (
        f"n_runs must be 0 on all-abstain, got {result.metadata}"
    )


# ---------------------------------------------------------------------------
# W-1 — runs_per_query field + nested loop (Spec §5.3)
# ---------------------------------------------------------------------------

def test_prompt_harness_runs_each_query_n_times(monkeypatch):
    """W-1: Each query must be run runs_per_query times (intra-query variance).

    With 2 test queries and runs_per_query=3, bb.run_user_input must be called
    6 times total (3 times with user_input='q1' and 3 times with user_input='q2').
    The total call count also equals len(test_queries) * runs_per_query.
    """
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-rr"
    bb.run_user_input.return_value = MagicMock(text="reply", model="m", raw={})

    monkeypatch.setattr(
        "llm_eval.optimizer.harness.run_eval",
        _stub_run_eval_factory(0.8),
    )

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1", "q2"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
        runs_per_query=3,
    )
    h.evaluate("variant")

    # Total invocations: 2 queries × 3 runs = 6
    assert bb.run_user_input.call_count == 6, (
        f"Expected 6 total calls (2 queries × 3 runs), got {bb.run_user_input.call_count}"
    )

    # Per-query repetition check: 'q1' called 3 times, 'q2' called 3 times
    all_inputs = [
        call.kwargs.get("user_input", call.args[0] if call.args else None)
        for call in bb.run_user_input.call_args_list
    ]
    q1_count = all_inputs.count("q1")
    q2_count = all_inputs.count("q2")
    assert q1_count == 3, (
        f"Expected 'q1' to be called 3 times, got {q1_count}. All inputs: {all_inputs}"
    )
    assert q2_count == 3, (
        f"Expected 'q2' to be called 3 times, got {q2_count}. All inputs: {all_inputs}"
    )


def test_prompt_harness_runs_per_query_default_is_3(monkeypatch):
    """W-1: Default runs_per_query=3; single query → 3 run_user_input calls."""
    bb = MagicMock()
    bb.create_agent_task.return_value = "scratch-def"
    bb.run_user_input.return_value = MagicMock(text="r", model="m", raw={})

    monkeypatch.setattr(
        "llm_eval.optimizer.harness.run_eval",
        _stub_run_eval_factory(0.9),
    )

    h = PromptEvalHarness(
        aut_bot_id="bot-1",
        aut_model="m",
        test_queries=["q1"],
        judge_config=MagicMock(),
        eval_criteria=[],
        cost_estimator=_StubCostEstimator(),
        bb_client=bb,
        # No runs_per_query → should default to 3
    )
    h.evaluate("variant")

    assert bb.run_user_input.call_count == 3, (
        f"Default runs_per_query=3, single query → 3 calls. Got {bb.run_user_input.call_count}"
    )

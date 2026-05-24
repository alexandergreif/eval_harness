"""Tests for llm_eval/optimizer/types.py (Phase 1 + Phase R.1 + Phase R.2)."""
import pytest
from llm_eval.optimizer.types import (
    Variant, IterationLog, OptimizationRun, StopReason, FailureReason, EvalScore,
)


# ---------------------------------------------------------------------------
# Phase 1 — Core types
# ---------------------------------------------------------------------------

def test_variant_has_required_fields():
    v = Variant(text="hello", score=0.9, cost=50, strategy="remove_examples", iter=1)
    assert v.text == "hello"
    assert v.score == 0.9
    assert v.cost == 50
    assert v.strategy == "remove_examples"
    assert v.iter == 1


def test_variant_baseline_strategy_is_none():
    v = Variant(text="hi", score=0.8, cost=100, strategy=None, iter=0)
    assert v.strategy is None


def test_stop_reason_values():
    assert StopReason.CONVERGED.value == "converged"
    assert StopReason.BUDGET_EXHAUSTED.value == "budget_exhausted"
    assert StopReason.MAX_ITER.value == "max_iter"
    assert StopReason.QUALITY_THRESHOLD_UNREACHABLE.value == "quality_threshold_unreachable"
    assert StopReason.ALL_VARIANTS_FAILED.value == "all_variants_failed"
    assert StopReason.CRASHED.value == "crashed"
    assert StopReason.ABORTED.value == "aborted"


def test_iteration_log_carries_variants_and_failures():
    log = IterationLog(
        iter=1,
        variants=[Variant("a", 0.9, 50, "s1", 1), Variant("b", 0.85, 40, "s2", 1)],
        failures=[("s3", FailureReason.TIMEOUT), ("s4", FailureReason.JUDGE_UNKNOWN)],
        new_best_text="a",
    )
    assert len(log.variants) == 2
    assert log.failures[0] == ("s3", FailureReason.TIMEOUT)
    assert log.new_best_text == "a"


def test_optimization_run_summary_fields():
    baseline = Variant("orig", 0.88, 180, None, 0)
    best = Variant("shorter", 0.84, 90, "compress_markup", 2)
    run = OptimizationRun(
        baseline=baseline,
        best=best,
        history=[],
        reason_for_stop=StopReason.CONVERGED,
        total_cb_spent=540,
    )
    assert run.savings_pct == pytest.approx(50.0, abs=0.1)  # (180-90)/180
    assert run.quality_delta == pytest.approx(-0.04, abs=0.001)


# ---------------------------------------------------------------------------
# Phase R.1 — EvalScore + Variant.variance
# ---------------------------------------------------------------------------

def test_eval_score_default_fields():
    s = EvalScore(value=0.85, cb_cost=120)
    assert s.value == 0.85
    assert s.cb_cost == 120
    assert s.cost_variance == 0.0
    assert s.answer is None
    assert s.explanation is None
    assert s.metadata == {}


def test_eval_score_full_fields():
    s = EvalScore(
        value=0.9, cb_cost=80, cost_variance=4.2,
        answer="The capital is Paris.",
        explanation="Direct, factually correct.",
        metadata={"unknown_count": 0, "n_runs": 3,
                  "model_usage": {"input_tokens": 120, "output_tokens": 8}},
    )
    assert s.cost_variance == 4.2
    assert s.metadata["model_usage"]["input_tokens"] == 120


def test_eval_score_value_can_be_none_for_abstention():
    s = EvalScore(value=None, cb_cost=0,
                  metadata={"failure": "all_judges_abstained"})
    assert s.value is None


def test_variant_carries_variance_field():
    v = Variant(text="hi", score=0.9, cost=80, strategy="a", iter=1, variance=2.5)
    assert v.variance == 2.5


def test_variant_variance_defaults_to_zero():
    v = Variant(text="hi", score=0.9, cost=80, strategy=None, iter=0)
    assert v.variance == 0.0


# ---------------------------------------------------------------------------
# Phase R.2 — FailureReason + EVAL_LIKELY_BROKEN
# ---------------------------------------------------------------------------

def test_stop_reason_includes_eval_likely_broken():
    assert StopReason.EVAL_LIKELY_BROKEN.value == "eval_likely_broken"


def test_failure_reason_enum_values():
    expected = {"agent_low_quality", "judge_unknown", "network",
                "timeout", "bad_spec", "min_info_density"}
    assert {r.value for r in FailureReason} == expected

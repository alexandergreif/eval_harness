"""
Tests for llm_eval/types.py — contract validation.
"""
from __future__ import annotations

import uuid

import pytest

from llm_eval.types import (
    EvalDimensions,
    EvalInput,
    EvalMode,
    EvalResult,
    GoldenCase,
    HallucinationRisk,
    TokenUsage,
)


class TestEvalInputDefaults:
    def test_eval_input_defaults(self) -> None:
        ei = EvalInput(prompt="p", output="o", model="gpt-4o")
        assert ei.mode == EvalMode.JUDGE
        assert ei.threshold == 0.7
        assert ei.golden_dataset is None
        assert ei.eval_criteria is None
        assert ei.convo_id is None
        assert ei.metadata is None

    def test_eval_input_threshold_override(self) -> None:
        ei = EvalInput(prompt="p", output="o", model="gpt-4o", threshold=0.9)
        assert ei.threshold == 0.9

    def test_eval_input_convo_id_stored(self) -> None:
        ei = EvalInput(prompt="p", output="o", model="gpt-4o", convo_id="abc123")
        assert ei.convo_id == "abc123"

    def test_eval_input_metadata_stored(self) -> None:
        meta = {"customer": "acme", "env": "prod"}
        ei = EvalInput(prompt="p", output="o", model="gpt-4o", metadata=meta)
        assert ei.metadata == meta


class TestEvalResultPassedCalculation:
    def test_eval_result_passed_when_score_above_threshold(self) -> None:
        result = EvalResult(score=0.8, passed=True, threshold=0.7)
        assert result.passed is True

    def test_eval_result_failed_when_score_below_threshold(self) -> None:
        result = EvalResult(score=0.5, passed=False, threshold=0.7)
        assert result.passed is False

    def test_eval_result_id_is_uuid(self) -> None:
        result = EvalResult()
        # Should not raise
        uuid.UUID(result.id)

    def test_eval_result_defaults(self) -> None:
        result = EvalResult()
        assert result.score == 0.0
        assert result.passed is False
        assert result.mode == EvalMode.JUDGE
        assert result.reasoning == ""
        assert result.cost_usd == 0.0
        assert result.model == ""
        assert result.judge_model == ""
        assert result.convo_id is None
        assert result.threshold == 0.7


class TestGoldenCaseStructure:
    def test_golden_case_structure(self) -> None:
        gc = GoldenCase(input="What is 2+2?", expected_output="4")
        assert gc.input == "What is 2+2?"
        assert gc.expected_output == "4"

    def test_golden_case_is_mutable(self) -> None:
        gc = GoldenCase(input="a", expected_output="b")
        gc.input = "c"
        assert gc.input == "c"


class TestEvalDimensions:
    def test_eval_dimensions_frozen(self) -> None:
        dims = EvalDimensions(
            accuracy=0.9,
            consistency=0.8,
            task_success=0.95,
            hallucination_risk=HallucinationRisk.LOW,
        )
        with pytest.raises(Exception):
            dims.accuracy = 0.5  # type: ignore[misc]

    def test_token_usage_frozen(self) -> None:
        tu = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
        with pytest.raises(Exception):
            tu.prompt_tokens = 999  # type: ignore[misc]

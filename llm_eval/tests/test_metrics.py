"""
Tests for llm_eval/cost.py and llm_eval/metrics.py.
"""
from __future__ import annotations

import pytest

from llm_eval.cost import calculate_cost, DEFAULT_COST_PER_1K_PROMPT, DEFAULT_COST_PER_1K_COMPLETION
from llm_eval.metrics import aggregate_score
from llm_eval.types import EvalDimensions, HallucinationRisk


class TestCostCalculation:
    def test_cost_calculation_gpt4o(self) -> None:
        # 1000 prompt tokens, 500 completion tokens
        # 1000/1000 * 0.0025 + 500/1000 * 0.01 = 0.0025 + 0.005 = 0.0075
        cost = calculate_cost("gpt-4o", 1000, 500)
        assert abs(cost - 0.0075) < 1e-9

    def test_cost_calculation_gpt4o_mini(self) -> None:
        # 2000 prompt tokens, 1000 completion tokens
        # 2000/1000 * 0.00015 + 1000/1000 * 0.0006 = 0.0003 + 0.0006 = 0.0009
        cost = calculate_cost("gpt-4o-mini", 2000, 1000)
        assert abs(cost - 0.0009) < 1e-9

    def test_cost_calculation_claude_sonnet(self) -> None:
        # 1000 prompt, 1000 completion
        # 1000/1000 * 0.003 + 1000/1000 * 0.015 = 0.003 + 0.015 = 0.018
        cost = calculate_cost("anthropic-claude-v3.5-sonnet", 1000, 1000)
        assert abs(cost - 0.018) < 1e-9

    def test_cost_unknown_model_returns_zero(self) -> None:
        cost = calculate_cost("unknown-model-xyz", 1000, 1000)
        assert cost == 0.0

    def test_cost_zero_tokens(self) -> None:
        cost = calculate_cost("gpt-4o", 0, 0)
        assert cost == 0.0

    def test_cost_override_tables(self) -> None:
        custom_prompt = {"custom-model": 0.01}
        custom_completion = {"custom-model": 0.02}
        cost = calculate_cost(
            "custom-model",
            1000,
            1000,
            cost_per_1k_prompt=custom_prompt,
            cost_per_1k_completion=custom_completion,
        )
        assert abs(cost - 0.03) < 1e-9


class TestScoreAggregation:
    def test_score_aggregation_all_high(self) -> None:
        dims = EvalDimensions(
            accuracy=1.0,
            consistency=1.0,
            task_success=1.0,
            hallucination_risk=HallucinationRisk.LOW,
        )
        score = aggregate_score(dims)
        assert score == 1.0

    def test_score_aggregation_mixed(self) -> None:
        dims = EvalDimensions(
            accuracy=0.8,
            consistency=0.6,
            task_success=0.7,
            hallucination_risk=HallucinationRisk.MEDIUM,
        )
        score = aggregate_score(dims)
        assert 0.0 <= score <= 1.0

    def test_score_aggregation_high_hallucination(self) -> None:
        dims = EvalDimensions(
            accuracy=0.9,
            consistency=0.9,
            task_success=0.9,
            hallucination_risk=HallucinationRisk.HIGH,
        )
        dims_low = EvalDimensions(
            accuracy=0.9,
            consistency=0.9,
            task_success=0.9,
            hallucination_risk=HallucinationRisk.LOW,
        )
        # High hallucination risk should produce a lower score
        assert aggregate_score(dims) < aggregate_score(dims_low)

    def test_score_aggregation_returns_float_in_range(self) -> None:
        dims = EvalDimensions(
            accuracy=0.5,
            consistency=0.5,
            task_success=0.5,
            hallucination_risk=HallucinationRisk.MEDIUM,
        )
        score = aggregate_score(dims)
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0

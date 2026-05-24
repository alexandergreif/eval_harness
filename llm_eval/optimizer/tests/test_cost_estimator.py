"""Tests for CB cost estimator (Phase 3)."""
from llm_eval.optimizer.cost_estimator import (
    CB_RATE_TABLE, CB_RATE_FALLBACK, estimate_cb_cost, count_tokens,
)


def test_table_includes_sonnet_4_6_and_haiku_4_5():
    assert "anthropic-claude-sonnet-4-6" in CB_RATE_TABLE
    assert CB_RATE_TABLE["anthropic-claude-sonnet-4-6"]["input_token"] == 3.333
    assert "anthropic-claude-haiku-4-5" in CB_RATE_TABLE
    assert CB_RATE_TABLE["anthropic-claude-haiku-4-5"]["input_token"] == 10


def test_known_model_cost_uses_table():
    # Sonnet 4.6: 3.333 input/CB, 0.667 output/CB
    # 3333 input tokens = 1000 CB; 667 output tokens = 1000 CB; total = 2000.
    cost = estimate_cb_cost(
        model="anthropic-claude-sonnet-4-6",
        prompt_tokens=3333,
        completion_tokens=667,
    )
    assert cost == 2000


def test_unknown_model_falls_back():
    # Fallback = gpt-4o-equivalent: 4 in/CB, 1 out/CB.
    # 400 input tokens = 100 CB; 100 output tokens = 100 CB; total 200.
    cost = estimate_cb_cost(
        model="some-unknown-model-9000",
        prompt_tokens=400,
        completion_tokens=100,
    )
    assert cost == 200


def test_ceiling_correctness():
    # Use a model with non-divisible rate: gpt-4o 4 in/CB
    # 5 prompt tokens / 4 = 1.25 → ceil 2 CB (input). 0 completion.
    cost = estimate_cb_cost(
        model="gpt-4o",
        prompt_tokens=5,
        completion_tokens=0,
    )
    assert cost == 2


def test_zero_tokens_returns_zero():
    assert estimate_cb_cost(
        model="anthropic-claude-haiku-4-5",
        prompt_tokens=0,
        completion_tokens=0,
    ) == 0


def test_count_tokens_uses_tiktoken_for_known_encoding():
    # cl100k_base for "hello world" should be 2 tokens.
    assert count_tokens("hello world", model="gpt-4o") == 2


def test_count_tokens_falls_back_to_char_div_4_for_unknown():
    # Unknown model → fallback heuristic: len/4 ceiled
    n = count_tokens("a" * 16, model="some-unknown-model-9000")
    assert n == 4

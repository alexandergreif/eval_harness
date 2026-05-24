"""Tests for shrink strategies (Phase 4)."""
from unittest.mock import MagicMock
from llm_eval.optimizer.strategies import (
    ShrinkStrategy, CompressMarkup,
    RemoveExamples, DropPoliteness, UseShorthand, StripRationale,
)


# ---------------------------------------------------------------------------
# Phase 4.1 — CompressMarkup (deterministic)
# ---------------------------------------------------------------------------

def test_compress_markup_collapses_multiple_blank_lines():
    text = "Header\n\n\n\nBody"
    out = CompressMarkup().apply(text, llm=None)
    assert out == "Header\n\nBody"


def test_compress_markup_strips_trailing_whitespace_per_line():
    text = "line1   \nline2\t\nline3"
    out = CompressMarkup().apply(text, llm=None)
    assert out == "line1\nline2\nline3"


def test_compress_markup_collapses_redundant_spaces():
    text = "this  has   multiple    spaces"
    out = CompressMarkup().apply(text, llm=None)
    assert out == "this has multiple spaces"


def test_compress_markup_is_idempotent():
    once = CompressMarkup().apply("a\n\n\nb   c", llm=None)
    twice = CompressMarkup().apply(once, llm=None)
    assert once == twice


def test_compress_markup_never_grows_text():
    text = "short"
    out = CompressMarkup().apply(text, llm=None)
    assert len(out) <= len(text)


def test_strategy_has_name_and_deterministic_flag():
    s = CompressMarkup()
    assert s.name == "compress_markup"
    assert s.deterministic is True


# ---------------------------------------------------------------------------
# Phase 4.2 — LLM-driven strategies
# ---------------------------------------------------------------------------

def _mock_llm(returned_text: str) -> MagicMock:
    """Build a mock BlockbrainClient.run_shrink_prompt that returns a fixed text."""
    llm = MagicMock()
    llm.run_shrink_prompt.return_value = returned_text
    return llm


def test_remove_examples_calls_llm_with_baseline():
    llm = _mock_llm("shortened")
    out = RemoveExamples().apply("baseline with examples", llm=llm)
    assert out == "shortened"
    llm.run_shrink_prompt.assert_called_once()
    # Verify the instruction mentions "examples"
    args, kwargs = llm.run_shrink_prompt.call_args
    full = (kwargs.get("instruction") or args[0]).lower()
    assert "example" in full


def test_llm_strategies_return_baseline_if_llm_output_is_longer():
    baseline = "abc"
    llm = _mock_llm("this is much longer than the baseline")
    out = RemoveExamples().apply(baseline, llm=llm)
    assert out == baseline   # no-op when LLM violates the contract


def test_drop_politeness_strategy_name():
    assert DropPoliteness().name == "drop_politeness"
    assert DropPoliteness().deterministic is False


def test_use_shorthand_strategy_name():
    assert UseShorthand().name == "use_shorthand"


def test_strip_rationale_strategy_name():
    assert StripRationale().name == "strip_rationale"


def test_llm_strategy_returns_baseline_on_llm_error():
    llm = MagicMock()
    llm.run_shrink_prompt.side_effect = RuntimeError("network down")
    baseline = "abc"
    out = DropPoliteness().apply(baseline, llm=llm)
    assert out == baseline

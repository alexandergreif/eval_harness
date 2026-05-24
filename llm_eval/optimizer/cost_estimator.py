"""Compute-Block cost estimation.

Source of truth for the rate table:
  botticelli/packages/blocky/src/api/compute_block/contants.py
  constant: NUMBER_OF_TOKENS_PER_COMPUTE_BLOCK_BY_MODEL

Each entry is interpreted as "X tokens per 1 Compute Block".
Accuracy is within ±10% of analytics-reported figures (estimated).
"""
from __future__ import annotations

from math import ceil

try:
    import tiktoken
    _TIKTOKEN_AVAILABLE = True
except ImportError:  # pragma: no cover
    _TIKTOKEN_AVAILABLE = False


CB_RATE_TABLE: dict[str, dict[str, float]] = {
    # Anthropic Claude
    "anthropic-claude-sonnet-4-6": {"input_token": 3.333, "output_token": 0.667},
    "anthropic-claude-sonnet-4-5": {"input_token": 3.333, "output_token": 0.667},
    "anthropic-claude-haiku-4-5":  {"input_token": 10,    "output_token": 2},
    "anthropic-claude-opus-4-6":   {"input_token": 2,     "output_token": 0.4},
    "anthropic-claude-opus-4-5":   {"input_token": 2,     "output_token": 0.4},
    "anthropic-claude-haiku-3":    {"input_token": 40,    "output_token": 8},
    # OpenAI
    "gpt-4o":                       {"input_token": 4,     "output_token": 1},
    "gpt-4o-mini":                  {"input_token": 66.667, "output_token": 16.667},
    "gpt-5":                        {"input_token": 8,     "output_token": 1},
    "gpt-5-mini":                   {"input_token": 40,    "output_token": 5},
    "gpt-5-nano":                   {"input_token": 200,   "output_token": 25},
    # Google
    "google-gemini-25-flash":       {"input_token": 66.667, "output_token": 16.667},
    "google-gemini-25-pro":         {"input_token": 6.667,  "output_token": 1.667},
}

CB_RATE_FALLBACK: dict[str, float] = {"input_token": 4, "output_token": 1}


def count_tokens(text: str, model: str) -> int:
    """Best-effort token count.

    Uses tiktoken's cl100k_base for known OpenAI/Anthropic-shaped models;
    falls back to ceil(len(text) / 4) for unknown encodings.
    """
    if _TIKTOKEN_AVAILABLE and model in CB_RATE_TABLE:
        try:
            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))
        except Exception:  # pragma: no cover — defensive
            pass
    return ceil(len(text) / 4)


def estimate_cb_cost(
    *,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> int:
    """Estimate CB cost given pre-counted tokens.

    Returns the smallest integer CB count that fully covers the consumption.
    Uses ceiling so the estimate never under-counts.
    """
    rate = CB_RATE_TABLE.get(model, CB_RATE_FALLBACK)
    if prompt_tokens == 0 and completion_tokens == 0:
        return 0
    cb = (prompt_tokens / rate["input_token"]) + (completion_tokens / rate["output_token"])
    return ceil(cb)


def estimate_input_only(*, model: str, text: str) -> int:
    """Token-footprint contribution as CBs, input-side only (for tool descriptions)."""
    tokens = count_tokens(text, model)
    rate = CB_RATE_TABLE.get(model, CB_RATE_FALLBACK)
    return ceil(tokens / rate["input_token"])

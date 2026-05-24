"""
Token-to-cost calculation per model.

Prices are per 1K tokens (USD). Defaults are provided for common models;
the caller can extend via EvalConfig.cost_per_1k_prompt / cost_per_1k_completion.

Note: Blockbrain's API does not surface token counts in the judge response.
      Token counts must be estimated by the caller or reported as 0 until
      Blockbrain exposes this data.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Default cost tables (USD per 1 000 tokens)
# ---------------------------------------------------------------------------

DEFAULT_COST_PER_1K_PROMPT: dict[str, float] = {
    "gpt-4o": 0.0025,
    "gpt-4o-mini": 0.00015,
    "anthropic-claude-v3.5-sonnet": 0.003,
    "anthropic-claude-v3.5-sonnet-v2": 0.003,
    "anthropic-claude-sonnet-4": 0.003,
    "anthropic-claude-opus-4": 0.015,
}

DEFAULT_COST_PER_1K_COMPLETION: dict[str, float] = {
    "gpt-4o": 0.01,
    "gpt-4o-mini": 0.0006,
    "anthropic-claude-v3.5-sonnet": 0.015,
    "anthropic-claude-v3.5-sonnet-v2": 0.015,
    "anthropic-claude-sonnet-4": 0.015,
    "anthropic-claude-opus-4": 0.075,
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def calculate_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    cost_per_1k_prompt: dict[str, float] | None = None,
    cost_per_1k_completion: dict[str, float] | None = None,
) -> float:
    """Calculate total cost in USD for a given model and token counts.

    Returns 0.0 for unknown models (logged at call-site if needed).

    Args:
        model: Model identifier as returned by Blockbrain (e.g. "gpt-4o").
        prompt_tokens: Number of prompt/input tokens.
        completion_tokens: Number of completion/output tokens.
        cost_per_1k_prompt: Override table; merged over defaults.
        cost_per_1k_completion: Override table; merged over defaults.

    Returns:
        Total cost in USD (float, >= 0.0). Returns 0.0 for unknown models.
    """
    prompt_table = {**DEFAULT_COST_PER_1K_PROMPT, **(cost_per_1k_prompt or {})}
    completion_table = {**DEFAULT_COST_PER_1K_COMPLETION, **(cost_per_1k_completion or {})}

    if model not in prompt_table and model not in completion_table:
        return 0.0

    prompt_cost = prompt_table.get(model, 0.0) * (prompt_tokens / 1000)
    completion_cost = completion_table.get(model, 0.0) * (completion_tokens / 1000)
    return prompt_cost + completion_cost

"""
Score aggregation and dimension normalization for llm_eval.

The aggregate_score function combines per-dimension floats and the
hallucination risk enum into a single [0.0, 1.0] score.

Weighting:
  - accuracy:        30%
  - consistency:     25%
  - task_success:    30%
  - hallucination:   15% (risk: low=1.0, medium=0.5, high=0.0)

This weighting can be adjusted without changing the public interface.
"""
from __future__ import annotations

from llm_eval.types import EvalDimensions, HallucinationRisk

# ---------------------------------------------------------------------------
# Hallucination risk → numeric penalty
# ---------------------------------------------------------------------------

_HALLUCINATION_SCORE: dict[HallucinationRisk, float] = {
    HallucinationRisk.LOW: 1.0,
    HallucinationRisk.MEDIUM: 0.5,
    HallucinationRisk.HIGH: 0.0,
}

# Dimension weights — must sum to 1.0
_WEIGHT_ACCURACY = 0.30
_WEIGHT_CONSISTENCY = 0.25
_WEIGHT_TASK_SUCCESS = 0.30
_WEIGHT_HALLUCINATION = 0.15


def aggregate_score(dimensions: EvalDimensions) -> float:
    """Compute a weighted aggregate score from EvalDimensions.

    Args:
        dimensions: Per-dimension scores from the judge.

    Returns:
        Weighted aggregate in [0.0, 1.0].
    """
    hallucination_score = _HALLUCINATION_SCORE.get(dimensions.hallucination_risk, 0.0)

    score = (
        dimensions.accuracy * _WEIGHT_ACCURACY
        + dimensions.consistency * _WEIGHT_CONSISTENCY
        + dimensions.task_success * _WEIGHT_TASK_SUCCESS
        + hallucination_score * _WEIGHT_HALLUCINATION
    )

    # Clamp to [0.0, 1.0] to guard against floating point drift
    return max(0.0, min(1.0, score))


def normalize_score(raw: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
    """Linearly normalize a raw score to [0.0, 1.0].

    Useful when a future judge returns scores on a different scale (e.g. 1-5).
    """
    if max_val == min_val:
        return 0.0
    return max(0.0, min(1.0, (raw - min_val) / (max_val - min_val)))

"""
Core types and dataclasses for the llm_eval library.

All public-facing data structures are defined here.
No network calls, no I/O — pure data model.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class EvalMode(str, Enum):
    """Evaluation strategy: LLM-as-Judge or Golden Dataset comparison."""
    JUDGE = "judge"
    GOLDEN = "golden"


class HallucinationRisk(str, Enum):
    """Risk level for hallucinated content in the evaluated output."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Core dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TokenUsage:
    """Token counts from the judge LLM call."""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True)
class EvalDimensions:
    """Per-dimension scores returned by the judge.

    All float scores are in [0.0, 1.0].
    """
    accuracy: float          # 0.0 - 1.0
    consistency: float       # 0.0 - 1.0
    task_success: float      # 0.0 - 1.0
    hallucination_risk: HallucinationRisk


@dataclass
class GoldenCase:
    """A single input/expected-output pair for golden dataset evaluation."""
    input: str
    expected_output: str


@dataclass(frozen=True)
class GoldenCaseResult:
    """Result for a single golden case within a dataset evaluation."""
    input: str
    expected_output: str
    actual_output: str
    strategy: str   # "exact_match" | "cosine_similarity" | "llm_judge_fallback"
    score: float    # 0.0 - 1.0
    reasoning: str


@dataclass
class EvalInput:
    """Input to the evaluation pipeline.

    ``threshold`` defaults to 0.7. Override per-call to tighten or relax pass criteria.
    ``convo_id`` links the evaluation to a source Cortex conversation for traceability.
    ``golden_dataset_id`` is the UUID of a persisted golden dataset (golden mode only).
      When a saved dataset is selected in the UI, pass its ID here so the FK column
      in eval_results is populated.  Leave None when the dataset was uploaded inline
      (not yet saved) or when mode != GOLDEN.
    """
    prompt: str
    output: str
    model: str
    mode: EvalMode = EvalMode.JUDGE
    golden_dataset: list[GoldenCase] | None = None
    golden_dataset_id: str | None = None  # FK to golden_datasets.id (golden mode only)
    eval_criteria: list[str] | None = None
    threshold: float = 0.7
    convo_id: str | None = None
    metadata: dict[str, str] | None = None


@dataclass
class BatchEvalResult:
    """Aggregate output of a run_batch_eval() call.

    ``results`` contains all successfully evaluated EvalResult objects.
    ``failures`` contains (convo_id, error_message) tuples for conversations
    that raised an LLMEvalError during evaluation.  Failures do not abort the
    batch — remaining conversations are always evaluated.
    """
    results: list["EvalResult"]
    failures: list[tuple[str, str]]


@dataclass
class EvalResult:
    """Output of a single evaluation run.

    ``id`` is a UUID generated at construction time.
    ``passed`` is True when ``score >= threshold``.
    ``timestamp`` is always UTC ISO-8601 (no timezone suffix).
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    mode: EvalMode = EvalMode.JUDGE
    score: float = 0.0                   # 0.0 - 1.0
    passed: bool = False                 # score >= threshold
    dimensions: EvalDimensions | None = None
    reasoning: str = ""
    token_usage: TokenUsage | None = None
    cost_usd: float = 0.0
    model: str = ""                      # model that produced the evaluated output
    judge_model: str = ""                # model used for judging (via Blockbrain)
    timestamp: str = ""                  # UTC ISO-8601, no tz suffix
    convo_id: str | None = None
    threshold: float = 0.7
    eval_input_prompt: str = ""          # original prompt (for audit trail)
    golden_dataset_id: str | None = None  # FK to golden_datasets.id (golden mode only)

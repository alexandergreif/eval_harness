"""
llm_eval — LLM Evaluation Pipeline

Public API:
    from llm_eval import run_eval, run_eval_for_conversation, run_batch_eval
    from llm_eval import EvalInput, EvalResult, EvalConfig, EvalMode

V0.2: Golden dataset mode fully implemented with layered strategy
(exact match -> cosine similarity -> LLM-judge fallback).

V0.3: Pareto-Front Prompt & Tool-Description Optimizer.
    from llm_eval import ParetoOptimizer, PromptEvalHarness, ToolAuditHarness
    from llm_eval import default_strategies, CompressMarkup, estimate_cb_cost
"""
from __future__ import annotations

from llm_eval.config import EvalConfig
from llm_eval.exceptions import (
    BlockbrainAPIError,
    ConfigurationError,
    DuplicateDatasetNameError,
    GoldenModeNotImplementedError,
    JudgeParseError,
    LLMEvalError,
)
from llm_eval.runner import run_batch_eval, run_eval, run_eval_for_conversation
from llm_eval.types import (
    BatchEvalResult,
    EvalDimensions,
    EvalInput,
    EvalMode,
    EvalResult,
    GoldenCase,
    GoldenCaseResult,
    HallucinationRisk,
    TokenUsage,
)

# v0.3 — optimizer surface
from llm_eval.optimizer.types import (
    EvalScore,
    FailureReason,
    IterationLog,
    OptimizationRun,
    StopReason,
    Variant,
)
from llm_eval.optimizer.pareto import ParetoOptimizer
from llm_eval.optimizer.harness import EvalHarness, PromptEvalHarness, ToolAuditHarness
from llm_eval.optimizer.strategies import (
    CompressMarkup,
    DropPoliteness,
    RemoveExamples,
    ShrinkStrategy,
    StripRationale,
    UseShorthand,
    default_strategies,
)
from llm_eval.optimizer.cost_estimator import (
    CB_RATE_FALLBACK,
    CB_RATE_TABLE,
    count_tokens,
    estimate_cb_cost,
    estimate_input_only,
)

__all__ = [
    # Entry points
    "run_eval",
    "run_eval_for_conversation",
    "run_batch_eval",
    # Core types
    "BatchEvalResult",
    "EvalInput",
    "EvalResult",
    "EvalConfig",
    "EvalMode",
    "EvalDimensions",
    "GoldenCase",
    "GoldenCaseResult",
    "HallucinationRisk",
    "TokenUsage",
    # Exceptions
    "LLMEvalError",
    "BlockbrainAPIError",
    "JudgeParseError",
    "ConfigurationError",
    "GoldenModeNotImplementedError",
    "DuplicateDatasetNameError",
    # v0.3 — optimizer types
    "EvalScore",
    "FailureReason",
    "IterationLog",
    "OptimizationRun",
    "StopReason",
    "Variant",
    # v0.3 — optimizer
    "ParetoOptimizer",
    "EvalHarness",
    "PromptEvalHarness",
    "ToolAuditHarness",
    # v0.3 — strategies
    "ShrinkStrategy",
    "CompressMarkup",
    "RemoveExamples",
    "DropPoliteness",
    "UseShorthand",
    "StripRationale",
    "default_strategies",
    # v0.3 — cost estimation
    "CB_RATE_TABLE",
    "CB_RATE_FALLBACK",
    "count_tokens",
    "estimate_cb_cost",
    "estimate_input_only",
]

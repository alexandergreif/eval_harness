"""
llm_eval — LLM Evaluation Pipeline

Public API:
    from llm_eval import run_eval, run_eval_for_conversation, run_batch_eval
    from llm_eval import EvalInput, EvalResult, EvalConfig, EvalMode

V0.2: Golden dataset mode fully implemented with layered strategy
(exact match -> cosine similarity -> LLM-judge fallback).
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
]

"""
Golden Dataset evaluation mode — full implementation (V0.2).

Layered evaluation strategy per case:
  1. Exact Match: actual.strip() == expected.strip() → score = 1.0
  2. Cosine Similarity: sentence-transformers all-MiniLM-L6-v2
     If similarity >= SIMILARITY_THRESHOLD (0.6) → use cosine score
  3. LLM-Judge Fallback: if cosine < 0.6 → delegate to JudgeRunner

Final EvalResult.score = arithmetic mean of per-case scores.

Security hardening:
  - V0.2-SEC-4: LLM fallback uses JudgeRunner (inherits SEC-F5 XML-delimiter
    prompt injection defense from build_judge_prompt). Does NOT build a custom
    prompt that would bypass the defense. golden_case.input flows through the
    same SEC-F5-protected path as any other judge prompt.
  - V0.2-SEC-5: Model revision pinned to a verified commit SHA. On first use,
    ~80MB is downloaded from huggingface.co and cached in
    ~/.cache/torch/sentence_transformers/. Document in README.

Environment variables:
  - GOLDEN_EMBEDDING_MODEL: override the default embedding model name
    (default: sentence-transformers/all-MiniLM-L6-v2)
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import datetime, timezone

import numpy as np
from sentence_transformers import SentenceTransformer

from llm_eval.config import EvalConfig
from llm_eval.exceptions import ConfigurationError, LLMEvalError
from llm_eval.types import EvalInput, EvalMode, EvalResult, GoldenCase, GoldenCaseResult

# V0.2-SEC-5: Pin the model revision to a verified commit SHA on HuggingFace.
# This prevents silent model poisoning if the HuggingFace repo is compromised.
# Verified: 2026-05-23 — fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9 is the
# stable HEAD of sentence-transformers/all-MiniLM-L6-v2 at time of implementation.
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9"


class GoldenRunner:
    """Evaluates LLM output against a golden dataset using a layered strategy.

    Strategy layers (applied per GoldenCase):
      1. Exact Match — if actual.strip() == expected.strip(), score = 1.0
      2. Cosine Similarity — sentence-transformers embedding comparison
         using the model specified by GOLDEN_EMBEDDING_MODEL env var
         (default: sentence-transformers/all-MiniLM-L6-v2, revision pinned).
         If cosine score >= SIMILARITY_THRESHOLD (0.6), return that score.
      3. LLM-Judge Fallback — if cosine score < 0.6, delegate to JudgeRunner.
         V0.2-SEC-4: the golden case's input flows through build_judge_prompt()
         which wraps it in <original_prompt> XML tags (SEC-F5 defense).

    The final EvalResult.score is the arithmetic mean of per-case scores.
    """

    SIMILARITY_THRESHOLD: float = 0.6
    DEFAULT_EMBEDDING_MODEL: str = MODEL_NAME

    def __init__(self, config: EvalConfig) -> None:
        """Initialize GoldenRunner. Lazily loads the embedding model.

        BlockbrainClient and JudgeRunner are constructed once here and reused
        for all _llm_judge_fallback calls within this instance lifetime.
        This avoids creating a new HTTP connection per fallback invocation.

        Args:
            config: Runtime EvalConfig (needed for LLM-judge fallback calls).
        """
        from llm_eval.blockbrain_client import BlockbrainClient
        from llm_eval.judge import JudgeRunner

        self._config = config
        model_name = os.environ.get("GOLDEN_EMBEDDING_MODEL", MODEL_NAME)
        try:
            # V0.2-SEC-5: Load with pinned revision. If GOLDEN_EMBEDDING_MODEL
            # is overridden via env var, revision pinning is skipped (user
            # responsibility to verify their custom model).
            if model_name == MODEL_NAME:
                self._model: SentenceTransformer = SentenceTransformer(
                    model_name, revision=MODEL_REVISION
                )
            else:
                self._model = SentenceTransformer(model_name)
        except Exception as exc:
            raise LLMEvalError(
                f"Failed to load embedding model '{model_name}': {exc}"
            ) from exc

        # V0.2-F1: Construct once, reuse for all fallback calls.
        # Contract section 1.4 requires "lazy construct, reuse" pattern.
        self._client = BlockbrainClient(config)
        self._judge_runner = JudgeRunner(client=self._client, config=config)

    def run(self, eval_input: EvalInput) -> EvalResult:
        """Evaluate eval_input.output against eval_input.golden_dataset.

        Args:
            eval_input: Must have mode=GOLDEN and golden_dataset set (non-empty).

        Returns:
            EvalResult with:
              - score = arithmetic mean of per-case scores
              - passed = score >= eval_input.threshold
              - mode = EvalMode.GOLDEN
              - reasoning = JSON-serialized list of per-case GoldenCaseResult
              - dimensions = None (golden mode does not produce judge dimensions)
              - golden_dataset_id = None (set by caller/runner if dataset is persisted)

        Raises:
            ConfigurationError: If golden_dataset is None or empty.
            LLMEvalError: If embedding model fails to load.
        """
        if not eval_input.golden_dataset:
            raise ConfigurationError(
                "EvalInput.golden_dataset must be set and non-empty for GOLDEN mode."
            )

        case_results: list[GoldenCaseResult] = []
        for case in eval_input.golden_dataset:
            case_result = self._evaluate_case(case, eval_input.output)
            case_results.append(case_result)

        # Arithmetic mean of all case scores
        score = sum(cr.score for cr in case_results) / len(case_results)
        passed = score >= eval_input.threshold

        # Serialize case results to JSON for the reasoning field
        reasoning = json.dumps(
            [asdict(cr) for cr in case_results],
            ensure_ascii=False,
            indent=2,
        )

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        return EvalResult(
            mode=EvalMode.GOLDEN,
            score=score,
            passed=passed,
            dimensions=None,  # Golden mode does not produce judge dimensions
            reasoning=reasoning,
            token_usage=None,
            cost_usd=0.0,
            model=eval_input.model,
            judge_model="",
            timestamp=timestamp,
            convo_id=eval_input.convo_id,
            threshold=eval_input.threshold,
            eval_input_prompt=eval_input.prompt,
            golden_dataset_id=None,  # Runner sets this from EvalInput.golden_dataset_id before persistence
        )

    def _evaluate_case(
        self, case: GoldenCase, actual_output: str
    ) -> GoldenCaseResult:
        """Apply layered strategy to a single golden case.

        Strategy order:
          1. Exact match (fastest, zero-network)
          2. Cosine similarity (local model inference)
          3. LLM-judge fallback (network call to Blockbrain)
        """
        # Layer 1: Exact match
        if self._exact_match(actual_output, case.expected_output):
            return GoldenCaseResult(
                input=case.input,
                expected_output=case.expected_output,
                actual_output=actual_output,
                strategy="exact_match",
                score=1.0,
                reasoning="Exact match: actual output equals expected output after strip.",
            )

        # Layer 2: Cosine similarity
        cosine_score = self._cosine_similarity(actual_output, case.expected_output)
        if cosine_score >= self.SIMILARITY_THRESHOLD:
            return GoldenCaseResult(
                input=case.input,
                expected_output=case.expected_output,
                actual_output=actual_output,
                strategy="cosine_similarity",
                score=cosine_score,
                reasoning=(
                    f"Cosine similarity score {cosine_score:.4f} >= "
                    f"threshold {self.SIMILARITY_THRESHOLD}."
                ),
            )

        # Layer 3: LLM-judge fallback
        # V0.2-SEC-4: case.input flows into build_judge_prompt() via JudgeRunner.run()
        # which wraps it in <original_prompt> XML tags (SEC-F5 defense).
        # No custom prompt is built here — all delegation is through JudgeRunner.
        judge_score = self._llm_judge_fallback(case, actual_output)
        return GoldenCaseResult(
            input=case.input,
            expected_output=case.expected_output,
            actual_output=actual_output,
            strategy="llm_judge_fallback",
            score=judge_score,
            reasoning=(
                f"Cosine similarity {cosine_score:.4f} < {self.SIMILARITY_THRESHOLD}; "
                f"LLM-judge fallback score: {judge_score:.4f}."
            ),
        )

    def _exact_match(self, actual: str, expected: str) -> bool:
        """Return True if actual.strip() == expected.strip().

        Case-sensitive. Whitespace stripped on both ends only.
        No normalization of internal whitespace, punctuation, or casing.
        Rationale: exact match should mean exact. Fuzzy/case-insensitive
        matching is handled by the cosine similarity layer.
        """
        return actual.strip() == expected.strip()

    def _cosine_similarity(self, actual: str, expected: str) -> float:
        """Compute cosine similarity using sentence-transformers.

        Returns float in [0.0, 1.0]. The model is loaded once in __init__
        and reused for all calls within a GoldenRunner instance lifetime.
        """
        embeddings = self._model.encode([actual, expected], convert_to_numpy=True)
        vec_a: np.ndarray = embeddings[0]
        vec_b: np.ndarray = embeddings[1]

        # Cosine similarity = dot product / (norm_a * norm_b)
        norm_a = float(np.linalg.norm(vec_a))
        norm_b = float(np.linalg.norm(vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0

        cosine = float(np.dot(vec_a, vec_b)) / (norm_a * norm_b)
        # Clamp to [0.0, 1.0] — floating point can produce values slightly outside
        return max(0.0, min(1.0, cosine))

    def _llm_judge_fallback(
        self, case: GoldenCase, actual_output: str
    ) -> float:
        """Delegate to JudgeRunner for a full judge evaluation.

        V0.2-SEC-4: The golden case's input flows through build_judge_prompt()
        (called inside JudgeRunner.run()) which wraps it in <original_prompt>
        XML tags. This is the same SEC-F5 XML-delimiter defense applied to
        all judge-mode prompts — no bypass, no custom prompt construction.

        V0.2-F1: Uses self._client and self._judge_runner (constructed once in
        __init__) rather than creating new instances per call. This satisfies
        the contract's "lazy construct, reuse" pattern (section 1.4).

        Creates a transient EvalInput with mode=JUDGE (not persisted to SQLite).
        Returns the judge's aggregate score.
        """
        transient_input = EvalInput(
            prompt=case.input,
            output=actual_output,
            model="unknown",  # model unknown at golden fallback time
            mode=EvalMode.JUDGE,
            threshold=self._config.default_threshold,
        )

        result = self._judge_runner.run(transient_input)
        return result.score

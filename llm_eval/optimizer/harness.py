"""Eval harnesses for the optimizer.

PromptEvalHarness scores a candidate system prompt against an AUT bot
by creating a scratch agent-task, running test queries through it,
judging each output, and deleting the task in finally: (DEC-9 pattern).

ToolAuditHarness scores a candidate tool description against the original
via a fidelity prompt, and measures its token-footprint contribution.

GAP-FIX 2: ToolAuditHarness now checks minimum info-density before calling
the fidelity judge. A candidate that drops ≥20% of content-bearing tokens
is short-circuited with EvalScore(value=0.0, metadata={"failure": "min_info_density"}).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from statistics import mean, stdev
from typing import Protocol

from llm_eval import run_eval
from llm_eval.optimizer.types import EvalScore
from llm_eval.types import EvalInput, EvalMode


class EvalHarness(Protocol):
    """Protocol for any harness that scores a candidate text."""

    def evaluate(self, candidate: str) -> EvalScore: ...


class _CostEstimatorLike(Protocol):
    """Protocol for the cost-estimator duck-type used by harnesses."""

    def estimate(
        self,
        *,
        model: str,
        prompt_text: str,
        completion_text: str,
    ) -> int: ...

    def estimate_input_only(self, *, model: str, text: str) -> int: ...


@dataclass
class PromptEvalHarness:
    """Score a candidate system prompt end-to-end.

    Creates a scratch agent-task (POST /cortex/agent-task), runs each
    test query through it via run_user_input, judges the output with the
    eval library, and deletes the scratch task in a finally: block.

    Args:
        aut_bot_id: The AUT (Application Under Test) bot ID.
        aut_model: Model string used for CB cost estimation.
        test_queries: List of queries to run per candidate.
        judge_config: EvalConfig used for judge evaluation.
        eval_criteria: Criteria passed to run_eval.
        cost_estimator: Duck-typed cost estimator (matches _CostEstimatorLike).
        bb_client: BlockbrainClient instance.
        runs_per_query: Number of times each query is repeated (Spec §5.3).
            Variance is intra-query: for each query we collect N cost samples,
            then compute overall stdev across all individual invocations.
            Default is 3, matching Spec §5.3 line 216.
    """

    aut_bot_id: str
    aut_model: str
    test_queries: list[str]
    judge_config: object          # EvalConfig
    eval_criteria: list[str]
    cost_estimator: _CostEstimatorLike
    bb_client: object             # BlockbrainClient
    runs_per_query: int = 3

    def evaluate(self, candidate: str) -> EvalScore:
        """Score candidate and return EvalScore(value=mean_score, cb_cost=total_cb_cost).

        Inner loop structure (Spec §5.3):
            for query in test_queries:
                for _ in range(runs_per_query):
                    invoke AUT, judge, collect score + cost

        Variance is computed across ALL individual invocations (intra-query
        stability: how much does cost vary when running the same query N times).
        This yields len(test_queries) * runs_per_query total invocations per
        variant.

        Raises:
            Any exception from run_eval or bb_client — the scratch task is
            always deleted in the finally: block regardless.
        """
        scratch_id: str = self.bb_client.create_agent_task(
            bot_id=self.aut_bot_id,
            prompt=candidate,
        )
        try:
            scores: list[float] = []
            costs: list[int] = []
            unknown_count = 0
            for query in self.test_queries:
                for _ in range(self.runs_per_query):
                    resp = self.bb_client.run_user_input(
                        bot_id=self.aut_bot_id,
                        agent_task_id=scratch_id,
                        user_input=query,
                    )
                    result = run_eval(
                        EvalInput(
                            prompt=query,
                            output=resp.text,
                            model=self.aut_model,
                            mode=EvalMode.JUDGE,
                            eval_criteria=self.eval_criteria,
                        ),
                        self.judge_config,
                    )
                    # W-3: judge abstain guard — None score means judge abstained.
                    # Increment unknown_count and skip so mean() is not called on None.
                    # Spec §5.3 lines 238-258: "if result.score is None: continue".
                    if result.score is None:
                        unknown_count += 1
                        continue
                    scores.append(result.score)
                    costs.append(
                        self.cost_estimator.estimate(
                            model=self.aut_model,
                            prompt_text=candidate + query,
                            completion_text=resp.text,
                        )
                    )
            # All judges abstained across all queries × runs.
            if not scores:
                return EvalScore(
                    value=None,
                    cb_cost=0,
                    metadata={
                        "unknown_count": unknown_count,
                        "n_runs": 0,
                        "failure": "all_judges_abstained",
                    },
                )
            total_cost = sum(costs)
            mean_score = mean(scores)
            cost_variance = stdev(costs) if len(costs) >= 2 else 0.0
            return EvalScore(
                value=mean_score,
                cb_cost=total_cost,
                cost_variance=cost_variance,
                metadata={"unknown_count": unknown_count, "n_runs": len(scores)},
            )
        finally:
            try:
                self.bb_client.delete_agent_task(scratch_id)
            except Exception:
                # Best-effort cleanup; never mask the original error.
                pass


@dataclass
class ToolAuditHarness:
    """Score a candidate tool description for semantic fidelity.

    Uses a fidelity judge (BlockbrainClient.run_shrink_prompt) to compare
    the candidate against the original description on a 0.0–1.0 scale.
    Token-footprint cost is estimated via cost_estimator.estimate_input_only.

    Args:
        original_description: The original (baseline) tool description.
        fidelity_judge: BlockbrainClient used to call the fidelity judge.
        aut_model: Model string for CB cost estimation.
        cost_estimator: Duck-typed cost estimator.
    """

    original_description: str
    fidelity_judge: object        # BlockbrainClient
    aut_model: str
    cost_estimator: _CostEstimatorLike

    def evaluate(self, candidate: str) -> EvalScore:
        """Score candidate tool description.

        GAP-FIX 2: Checks minimum info-density (Spec §5.3) before calling
        the fidelity judge. A candidate that does not preserve ≥80% of the
        original's content-bearing tokens is short-circuited with value=0.0
        and metadata={"failure": "min_info_density"}.

        Returns:
            EvalScore with value=fidelity_score 0.0–1.0, cb_cost=estimated_cost.
        """
        # GAP-FIX 2c — minimum info-density guard (Spec §5.3)
        if not _meets_min_info_density(self.original_description, candidate):
            return EvalScore(
                value=0.0,
                cb_cost=len(candidate),
                explanation="rejected: content-token-set not preserved",
                metadata={"failure": "min_info_density"},
            )

        score = self._fidelity_score(candidate)
        cost = self.cost_estimator.estimate_input_only(
            model=self.aut_model,
            text=candidate,
        )
        return EvalScore(value=score, cb_cost=cost)

    def _fidelity_score(self, candidate: str) -> float:
        """Ask the fidelity judge to rate how well candidate describes the same tool."""
        instruction = (
            "On a scale from 0.0 to 1.0, how confidently does the CANDIDATE "
            "describe the same tool as the ORIGINAL? Reply with only the number."
        )
        prompt = (
            f"ORIGINAL: {self.original_description}\n"
            f"CANDIDATE: {candidate}"
        )
        raw = self.fidelity_judge.run_shrink_prompt(
            instruction=instruction,
            content=prompt,
        )
        try:
            score = float(str(raw).strip())
        except (ValueError, AttributeError):
            return 0.0
        return max(0.0, min(1.0, score))


# ---------------------------------------------------------------------------
# GAP-FIX 2 — Minimum info-density helper (Spec §5.3)
# ---------------------------------------------------------------------------

# Stopwords used by the min-info-density check.
_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "could", "should", "may", "might", "can", "shall",
    "to", "of", "in", "on", "at", "by", "for", "with", "from", "that",
    "this", "it", "its", "as", "not", "no", "if", "then", "so", "yet",
    "when", "where", "who", "which", "how", "all", "any", "each", "some",
    "there", "their", "they", "them", "than", "into", "through", "about",
    "over", "after", "before", "between", "also", "more", "such", "only",
    "up", "out", "what", "other",
})

_CONTENT_TOKEN_RE = re.compile(r"\b\w{4,}\b")


def _content_tokens(text: str) -> frozenset[str]:
    """Extract content-bearing token set: 4+ char words, lowercased, minus stopwords."""
    words = _CONTENT_TOKEN_RE.findall(text.lower())
    return frozenset(w for w in words if w not in _STOPWORDS)


def _meets_min_info_density(original: str, candidate: str, threshold: float = 0.80) -> bool:
    """Return True iff candidate preserves ≥threshold fraction of original's content tokens.

    Spec §5.3: An empty candidate always fails (returns False).
    A candidate that retains ≥80% of the original's content-bearing token set passes.
    """
    if not candidate or not candidate.strip():
        return False
    orig_tokens = _content_tokens(original)
    if not orig_tokens:
        # If original has no content tokens, any non-empty candidate passes.
        return True
    cand_tokens = _content_tokens(candidate)
    preserved = len(orig_tokens & cand_tokens) / len(orig_tokens)
    return preserved >= threshold

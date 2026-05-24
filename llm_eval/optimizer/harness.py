"""Eval harnesses for the optimizer.

PromptEvalHarness scores a candidate system prompt against an AUT bot
by creating a scratch agent-task, running test queries through it,
judging each output, and deleting the task in finally: (DEC-9 pattern).

ToolAuditHarness scores a candidate tool description against the original
via a fidelity prompt, and measures its token-footprint contribution.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Protocol

from llm_eval import run_eval
from llm_eval.types import EvalInput, EvalMode


class EvalHarness(Protocol):
    """Protocol for any harness that scores a candidate text."""

    def evaluate(self, candidate: str) -> tuple[float, int]: ...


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
    """

    aut_bot_id: str
    aut_model: str
    test_queries: list[str]
    judge_config: object          # EvalConfig
    eval_criteria: list[str]
    cost_estimator: _CostEstimatorLike
    bb_client: object             # BlockbrainClient

    def evaluate(self, candidate: str) -> tuple[float, int]:
        """Score candidate and return (mean_score, total_cb_cost).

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
            for query in self.test_queries:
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
                scores.append(result.score)
                costs.append(
                    self.cost_estimator.estimate(
                        model=self.aut_model,
                        prompt_text=candidate + query,
                        completion_text=resp.text,
                    )
                )
            return mean(scores) if scores else 0.0, sum(costs)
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

    def evaluate(self, candidate: str) -> tuple[float, int]:
        """Score candidate tool description.

        Returns:
            (fidelity_score 0.0–1.0, estimated_cb_cost)
        """
        score = self._fidelity_score(candidate)
        cost = self.cost_estimator.estimate_input_only(
            model=self.aut_model,
            text=candidate,
        )
        return score, cost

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

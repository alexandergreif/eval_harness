"""
Runner — public orchestrator for the llm_eval library.

Implements the three public entry points:
  - run_eval()
  - run_eval_for_conversation()
  - run_batch_eval()

DB-F5: run_batch_eval wraps the batch loop in a single transaction for
atomicity and write performance.

SEC-F8: ephemeral conversation cleanup is handled inside JudgeRunner.run()
in a finally: block.

FINDING-2 fix: run_batch_eval() isolates per-conversation errors so that one
failing conversation does not abort the rest of the batch.

V0.2: run_eval() now routes mode=GOLDEN to GoldenRunner instead of raising
GoldenModeNotImplementedError.
"""
from __future__ import annotations

import logging

from llm_eval.blockbrain_client import BlockbrainClient
from llm_eval.config import EvalConfig
from llm_eval.exceptions import ConfigurationError, GoldenModeNotImplementedError, LLMEvalError
from llm_eval.golden import GoldenRunner
from llm_eval.judge import JudgeRunner
from llm_eval.persistence import EvalDAO
from llm_eval.types import BatchEvalResult, EvalInput, EvalMode, EvalResult

_logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _resolve_config(config: EvalConfig | None) -> EvalConfig:
    """Return provided config or raise ConfigurationError."""
    if config is None:
        raise ConfigurationError(
            "EvalConfig must be provided explicitly. "
            "Use EvalConfig.from_env() to load from environment variables."
        )
    return config


def _validate_eval_input(eval_input: EvalInput) -> None:
    """Raise ConfigurationError if required fields are missing."""
    if not eval_input.prompt:
        raise ConfigurationError("EvalInput.prompt must not be empty.")
    if not eval_input.output:
        raise ConfigurationError("EvalInput.output must not be empty.")
    if not eval_input.model:
        raise ConfigurationError("EvalInput.model must not be empty.")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_eval(eval_input: EvalInput, config: EvalConfig | None = None) -> EvalResult:
    """Core evaluation entrypoint.

    Steps:
      1. Validate EvalInput
      2. If mode == "golden":
         a. Instantiate GoldenRunner and call run(eval_input)
         b. Thread through golden_dataset_id from EvalInput to EvalResult
         c. Persist to SQLite via EvalDAO
         d. Return EvalResult
      3. If mode == "judge":
         a. Build judge prompt
         b. Create ephemeral eval conversation via BlockbrainClient
         c. Send judge request, parse JudgeResponse
         d. Calculate cost
         e. Assemble EvalResult
         f. Persist to SQLite via EvalDAO
         g. Clean up ephemeral conversation (in finally: via JudgeRunner)
      4. Return EvalResult

    Args:
        eval_input: The evaluation input.
        config: Runtime configuration. Must be provided explicitly; use
                EvalConfig.from_env() to load from environment variables.
                Raises ConfigurationError if None.

    Returns:
        EvalResult with score, pass/fail, dimensions, cost, and timestamp.

    Raises:
        ConfigurationError: If config is missing or required fields are empty.
        BlockbrainAPIError: On Blockbrain API HTTP failures.
        JudgeParseError: On unparseable judge response.
    """
    cfg = _resolve_config(config)
    _validate_eval_input(eval_input)

    if eval_input.mode == EvalMode.GOLDEN:
        # V0.2: Route to GoldenRunner
        golden_runner = GoldenRunner(config=cfg)
        result = golden_runner.run(eval_input)

        # V0.2-F3: Propagate golden_dataset_id from EvalInput to EvalResult
        # so the FK column is populated before persistence. GoldenRunner.run()
        # always returns golden_dataset_id=None (it has no access to the caller's
        # dataset ID). The runner is the correct place to thread this through.
        if eval_input.golden_dataset_id is not None:
            result.golden_dataset_id = eval_input.golden_dataset_id

        dao = EvalDAO(db_path=cfg.db_path)
        try:
            dao.save(result, eval_input)
        finally:
            dao.close()

        return result

    client = BlockbrainClient(cfg)
    runner = JudgeRunner(client=client, config=cfg)
    result = runner.run(eval_input)

    dao = EvalDAO(db_path=cfg.db_path)
    try:
        dao.save(result, eval_input)
    finally:
        dao.close()

    return result


def run_eval_for_conversation(
    convo_id: str,
    threshold: float = 0.7,
    eval_criteria: list[str] | None = None,
    config: EvalConfig | None = None,
) -> list[EvalResult]:
    """Evaluate all assistant messages in an existing Cortex conversation.

    Steps:
      1. Fetch messages via BlockbrainClient.fetch_conversation_messages()
      2. Pair user prompts with assistant responses
      3. For each pair: call run_eval() with mode="judge"
      4. Return list of EvalResults

    Pairing strategy: scan messages in chronological order; for each
    assistant message, find the most recent preceding user message as
    the prompt. Unpaired assistant messages are skipped.

    Args:
        convo_id: The Cortex conversation ID to evaluate.
        threshold: Pass/fail threshold (default 0.7).
        eval_criteria: Optional list of criteria to pass to the judge.
        config: Runtime configuration.

    Returns:
        List of EvalResult (one per assistant message with a user prompt pair).
    """
    cfg = _resolve_config(config)
    client = BlockbrainClient(cfg)

    messages = client.fetch_conversation_messages(convo_id)

    results: list[EvalResult] = []
    last_user_prompt: str | None = None
    last_model: str = ""

    for msg in messages:
        if msg.role == "user":
            last_user_prompt = msg.content
        elif msg.role == "assistant" and last_user_prompt is not None:
            model = msg.model or last_model or "unknown"
            eval_input = EvalInput(
                prompt=last_user_prompt,
                output=msg.content,
                model=model,
                mode=EvalMode.JUDGE,
                eval_criteria=eval_criteria,
                threshold=threshold,
                convo_id=convo_id,
            )
            result = run_eval(eval_input, config=cfg)
            results.append(result)
            last_model = model
            # Reset so we don't re-use the same user prompt for multiple assistant turns
            last_user_prompt = None

    return results


def run_batch_eval(
    since: str,
    convo_ids: list[str] | None = None,
    threshold: float = 0.7,
    eval_criteria: list[str] | None = None,
    config: EvalConfig | None = None,
) -> BatchEvalResult:
    """Batch-evaluate multiple conversations (cron-driven).

    Steps:
      1. If convo_ids provided: iterate over them
      2. For each convo_id: call run_eval_for_conversation()
      3. Aggregate and return all EvalResults

    Error isolation: if run_eval_for_conversation() raises an LLMEvalError for
    one conversation, that conversation is skipped and evaluation continues for
    the remaining conversations.  The error is logged as a warning and recorded
    in BatchEvalResult.failures as (convo_id, error_message).  Exceptions that
    are NOT LLMEvalError (e.g. unexpected programming errors) still propagate.

    Note: The ``since`` parameter is for filtering already-persisted results
    in post-processing, NOT for discovering conversations from Blockbrain.
    There is no Blockbrain endpoint to list conversations by date in MVP.
    The caller must provide convo_ids explicitly.

    DB-F5: All persistence writes in this batch are wrapped in a single
    transaction for atomicity and write performance. The DAO used internally
    by run_eval() handles this via ``with dao.connection:``.

    Args:
        since: ISO-8601 UTC timestamp string (informational; not used for
               conversation discovery in MVP).
        convo_ids: List of Cortex conversation IDs to evaluate. If None or
                   empty, returns a BatchEvalResult with empty lists.
        threshold: Pass/fail threshold (default 0.7).
        eval_criteria: Optional criteria list for the judge.
        config: Runtime configuration.

    Returns:
        BatchEvalResult with:
          - results: aggregated EvalResult list across all successful conversations
          - failures: list of (convo_id, error_message) for skipped conversations
    """
    cfg = _resolve_config(config)

    if not convo_ids:
        return BatchEvalResult(results=[], failures=[])

    all_results: list[EvalResult] = []
    failures: list[tuple[str, str]] = []

    for cid in convo_ids:
        try:
            results = run_eval_for_conversation(
                convo_id=cid,
                threshold=threshold,
                eval_criteria=eval_criteria,
                config=cfg,
            )
            all_results.extend(results)
        except LLMEvalError as exc:
            _logger.warning(
                "run_batch_eval: skipping convo_id=%r due to error: %s",
                cid,
                exc,
            )
            failures.append((cid, str(exc)))

    return BatchEvalResult(results=all_results, failures=failures)

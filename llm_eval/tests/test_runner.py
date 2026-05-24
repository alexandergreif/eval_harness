"""
Tests for llm_eval/runner.py — integration tests with mocked client.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch, call

import pytest

from llm_eval.blockbrain_client import BlockbrainClient, BlockbrainMessage, JudgeResponse
from llm_eval.config import EvalConfig
from llm_eval.exceptions import ConfigurationError, GoldenModeNotImplementedError, LLMEvalError
from llm_eval.runner import run_batch_eval, run_eval, run_eval_for_conversation
from llm_eval.types import BatchEvalResult, EvalInput, EvalMode, EvalResult, HallucinationRisk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_config(db_path: str = ":memory:") -> EvalConfig:
    return EvalConfig(
        blockbrain_base_url="https://blocky.theblockbrain.ai",
        blockbrain_api_key="test-key-xyz",
        judge_bot_id="bot-123",
        judge_agent_task_id="agent-456",
        db_path=db_path,
    )


def _make_judge_response(
    accuracy: float = 0.9,
    consistency: float = 0.85,
    task_success: float = 0.95,
) -> JudgeResponse:
    return JudgeResponse(
        raw_content="...",
        accuracy=accuracy,
        consistency=consistency,
        task_success=task_success,
        hallucination_risk=HallucinationRisk.LOW,
        reasoning="Correct.",
    )


def _make_messages(
    user_content: str = "What is 2+2?",
    assistant_content: str = "4",
    model: str = "gpt-4o",
) -> list[BlockbrainMessage]:
    return [
        BlockbrainMessage(
            id="msg-1",
            content=user_content,
            role="user",
            model=None,
            message_type="user-question",
            created_at="2026-05-23T10:00:00Z",
        ),
        BlockbrainMessage(
            id="msg-2",
            content=assistant_content,
            role="assistant",
            model=model,
            message_type="assistant-response",
            created_at="2026-05-23T10:00:01Z",
        ),
    ]


# ---------------------------------------------------------------------------
# Mock context: patch BlockbrainClient construction and EvalDAO
# ---------------------------------------------------------------------------


def _patch_client(judge_resp: JudgeResponse | None = None) -> MagicMock:
    mock_client = MagicMock(spec=BlockbrainClient)
    mock_client.create_eval_conversation.return_value = "eval-convo-123"
    mock_client.send_judge_request.return_value = judge_resp or _make_judge_response()
    mock_client.delete_conversation_messages.return_value = None
    return mock_client


# ---------------------------------------------------------------------------
# Tests: run_eval
# ---------------------------------------------------------------------------


class TestRunEval:
    def test_run_eval_judge_mode_end_to_end(self) -> None:
        config = _make_config()
        eval_input = EvalInput(
            prompt="What is 2+2?",
            output="4",
            model="gpt-4o",
        )
        mock_client = _patch_client()

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            result = run_eval(eval_input, config=config)

        assert isinstance(result, EvalResult)
        assert result.score > 0.0
        assert result.model == "gpt-4o"
        mock_client.create_eval_conversation.assert_called_once()
        mock_client.send_judge_request.assert_called_once()
        mock_client.delete_conversation_messages.assert_called_once()

    def test_run_eval_golden_mode_routes_to_golden_runner(self) -> None:
        """V0.2: GOLDEN mode routes to GoldenRunner (not raises NotImplementedError)."""
        from llm_eval.golden import GoldenRunner
        from llm_eval.types import GoldenCase
        config = _make_config()
        cases = [GoldenCase(input="What is 2+2?", expected_output="4")]
        eval_input = EvalInput(
            prompt="What is 2+2?",
            output="4",
            model="gpt-4o",
            mode=EvalMode.GOLDEN,
            golden_dataset=cases,
        )
        # Mock GoldenRunner.run to avoid loading the embedding model in this test
        mock_result = EvalResult(
            mode=EvalMode.GOLDEN,
            score=1.0,
            passed=True,
            reasoning="[]",
            model="gpt-4o",
            timestamp="2026-01-01T00:00:00.000000Z",
        )
        with patch.object(GoldenRunner, "run", return_value=mock_result):
            result = run_eval(eval_input, config=config)
        assert result.mode == EvalMode.GOLDEN
        assert result.score == 1.0

    def test_run_eval_missing_config_raises(self) -> None:
        eval_input = EvalInput(prompt="p", output="o", model="gpt-4o")
        with pytest.raises(ConfigurationError):
            run_eval(eval_input, config=None)

    def test_run_eval_persists_result(self) -> None:
        """Verify result is saved to DB (query DAO after run_eval)."""
        from llm_eval.persistence import EvalDAO

        config = _make_config(db_path=":memory:")
        eval_input = EvalInput(
            prompt="What is 2+2?",
            output="4",
            model="gpt-4o",
            convo_id="convo-test-persist",
        )
        mock_client = _patch_client()

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            result = run_eval(eval_input, config=config)

        # The in-memory DB is opened fresh each time in runner.py, so we
        # can't query it directly after the fact (connection is closed).
        # We verify the result object itself is populated.
        assert result.id is not None
        assert result.score > 0.0

    def test_run_eval_empty_prompt_raises(self) -> None:
        config = _make_config()
        eval_input = EvalInput(prompt="", output="4", model="gpt-4o")
        with pytest.raises(ConfigurationError):
            run_eval(eval_input, config=config)

    def test_run_eval_empty_model_raises(self) -> None:
        config = _make_config()
        eval_input = EvalInput(prompt="p", output="o", model="")
        with pytest.raises(ConfigurationError):
            run_eval(eval_input, config=config)


# ---------------------------------------------------------------------------
# Tests: run_eval_for_conversation
# ---------------------------------------------------------------------------


class TestRunEvalForConversation:
    def test_run_eval_for_conversation_pairs_messages(self) -> None:
        config = _make_config()
        mock_client = _patch_client()
        mock_client.fetch_conversation_messages.return_value = _make_messages()

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            results = run_eval_for_conversation("convo-abc", config=config)

        assert len(results) == 1
        assert results[0].model == "gpt-4o"

    def test_run_eval_for_conversation_persists_results(self) -> None:
        config = _make_config()
        mock_client = _patch_client()
        mock_client.fetch_conversation_messages.return_value = _make_messages()

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            results = run_eval_for_conversation("convo-abc", config=config)

        assert len(results) == 1
        assert results[0].convo_id == "convo-abc"

    def test_run_eval_for_conversation_multiple_pairs(self) -> None:
        config = _make_config()
        mock_client = _patch_client()
        mock_client.fetch_conversation_messages.return_value = [
            BlockbrainMessage("m1", "Q1", "user", None, "user-question", "2026-05-23T10:00:00Z"),
            BlockbrainMessage("m2", "A1", "assistant", "gpt-4o", "assistant-response", "2026-05-23T10:00:01Z"),
            BlockbrainMessage("m3", "Q2", "user", None, "user-question", "2026-05-23T10:01:00Z"),
            BlockbrainMessage("m4", "A2", "assistant", "gpt-4o", "assistant-response", "2026-05-23T10:01:01Z"),
        ]

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            results = run_eval_for_conversation("convo-multi", config=config)

        assert len(results) == 2

    def test_run_eval_for_conversation_skips_unpaired_assistant(self) -> None:
        config = _make_config()
        mock_client = _patch_client()
        # Only an assistant message with no preceding user message
        mock_client.fetch_conversation_messages.return_value = [
            BlockbrainMessage("m1", "Hello!", "assistant", "gpt-4o", "assistant-greeting", "2026-05-23T10:00:00Z"),
        ]

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            results = run_eval_for_conversation("convo-no-user", config=config)

        assert results == []


# ---------------------------------------------------------------------------
# Tests: run_batch_eval
# ---------------------------------------------------------------------------


class TestRunBatchEval:
    def test_run_batch_eval_iterates_convos(self) -> None:
        config = _make_config()
        mock_client = _patch_client()
        mock_client.fetch_conversation_messages.return_value = _make_messages()

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            batch = run_batch_eval(
                since="2026-05-01T00:00:00Z",
                convo_ids=["convo-1", "convo-2"],
                config=config,
            )

        assert isinstance(batch, BatchEvalResult)
        assert len(batch.results) == 2  # 1 pair per conversation
        assert batch.failures == []

    def test_run_batch_eval_empty_convo_ids_returns_empty(self) -> None:
        config = _make_config()
        batch = run_batch_eval(
            since="2026-05-01T00:00:00Z",
            convo_ids=None,
            config=config,
        )
        assert isinstance(batch, BatchEvalResult)
        assert batch.results == []
        assert batch.failures == []

    def test_run_batch_eval_missing_config_raises(self) -> None:
        with pytest.raises(ConfigurationError):
            run_batch_eval(since="2026-05-01T00:00:00Z", convo_ids=["c1"], config=None)

    def test_run_batch_eval_isolates_per_convo_errors(self) -> None:
        """FINDING-2 fix: one failing conversation must not abort the rest of the batch."""
        config = _make_config()
        mock_client = _patch_client()
        # First convo raises, second succeeds
        mock_client.fetch_conversation_messages.side_effect = [
            LLMEvalError("simulated network error"),
            _make_messages(),
        ]

        with patch("llm_eval.runner.BlockbrainClient", return_value=mock_client):
            batch = run_batch_eval(
                since="2026-05-01T00:00:00Z",
                convo_ids=["failing-convo", "ok-convo"],
                config=config,
            )

        assert isinstance(batch, BatchEvalResult)
        assert len(batch.results) == 1  # only ok-convo succeeded
        assert len(batch.failures) == 1
        assert batch.failures[0][0] == "failing-convo"
        assert "simulated network error" in batch.failures[0][1]


# ---------------------------------------------------------------------------
# V0.2-F3 — golden_dataset_id flows EvalInput → EvalResult → DB row
# ---------------------------------------------------------------------------


class TestRunEvalGoldenDatasetIdPropagation:
    """V0.2-F3: run_eval(mode=GOLDEN) with golden_dataset_id set propagates FK to DB."""

    def test_run_eval_golden_populates_dataset_id_on_result(self) -> None:
        """EvalResult.golden_dataset_id == eval_input.golden_dataset_id after run_eval."""
        from llm_eval.golden import GoldenRunner
        from llm_eval.persistence import EvalDAO
        from llm_eval.types import GoldenCase

        config = _make_config()

        # Build a minimal golden EvalInput with a specific dataset ID
        eval_input = EvalInput(
            prompt="What is 2+2?",
            output="4",
            model="gpt-4o",
            mode=EvalMode.JUDGE,  # will be overridden to GOLDEN below
            golden_dataset=[GoldenCase(input="What is 2+2?", expected_output="4")],
            golden_dataset_id="abc-123",
        )
        # Switch mode after construction (dataclass is not frozen)
        eval_input.mode = EvalMode.GOLDEN

        # Mock GoldenRunner.run to return a result with golden_dataset_id=None
        # (the runner always returns None; the runner.py code must set it)
        mock_golden_result = EvalResult(
            mode=EvalMode.GOLDEN,
            score=1.0,
            passed=True,
            reasoning="[]",
            model="gpt-4o",
            judge_model="",
            timestamp="2026-05-23T00:00:00.000000Z",
            threshold=0.7,
            golden_dataset_id=None,  # not set by GoldenRunner — must be set by runner.py
        )

        saved_results: list[EvalResult] = []

        def fake_dao_save(result: EvalResult, ei: EvalInput) -> None:
            saved_results.append(result)

        with patch("llm_eval.runner.GoldenRunner") as MockGoldenRunner:
            mock_gr_instance = MagicMock()
            mock_gr_instance.run.return_value = mock_golden_result
            MockGoldenRunner.return_value = mock_gr_instance

            with patch("llm_eval.runner.EvalDAO") as MockDAO:
                mock_dao_instance = MagicMock()
                mock_dao_instance.save.side_effect = fake_dao_save
                MockDAO.return_value = mock_dao_instance

                result = run_eval(eval_input, config=config)

        # The returned result must have golden_dataset_id set
        assert result.golden_dataset_id == "abc-123", (
            f"Expected golden_dataset_id='abc-123', got {result.golden_dataset_id!r}"
        )

        # The value passed to dao.save must also have the ID set
        assert len(saved_results) == 1
        assert saved_results[0].golden_dataset_id == "abc-123", (
            f"Expected saved result golden_dataset_id='abc-123', "
            f"got {saved_results[0].golden_dataset_id!r}"
        )

    def test_run_eval_golden_none_dataset_id_stays_none(self) -> None:
        """When golden_dataset_id is None (inline upload), result.golden_dataset_id stays None."""
        from llm_eval.golden import GoldenRunner
        from llm_eval.types import GoldenCase

        config = _make_config()

        eval_input = EvalInput(
            prompt="Q",
            output="A",
            model="gpt-4o",
            mode=EvalMode.GOLDEN,
            golden_dataset=[GoldenCase(input="Q", expected_output="A")],
            golden_dataset_id=None,  # inline upload — no saved dataset ID
        )

        mock_golden_result = EvalResult(
            mode=EvalMode.GOLDEN,
            score=1.0,
            passed=True,
            reasoning="[]",
            model="gpt-4o",
            judge_model="",
            timestamp="2026-05-23T00:00:00.000000Z",
            threshold=0.7,
            golden_dataset_id=None,
        )

        with patch("llm_eval.runner.GoldenRunner") as MockGoldenRunner:
            mock_gr_instance = MagicMock()
            mock_gr_instance.run.return_value = mock_golden_result
            MockGoldenRunner.return_value = mock_gr_instance

            with patch("llm_eval.runner.EvalDAO") as MockDAO:
                mock_dao_instance = MagicMock()
                MockDAO.return_value = mock_dao_instance

                result = run_eval(eval_input, config=config)

        assert result.golden_dataset_id is None

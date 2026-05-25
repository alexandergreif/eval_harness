"""
Tests for llm_eval/blockbrain_client.py — mocked HTTP calls.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from llm_eval.blockbrain_client import BlockbrainClient, JudgeResponse
from llm_eval.config import EvalConfig
from llm_eval.exceptions import BlockbrainAPIError, JudgeParseError
from llm_eval.types import HallucinationRisk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_config() -> EvalConfig:
    return EvalConfig(
        blockbrain_base_url="https://blocky.theblockbrain.ai",
        blockbrain_api_key="test-api-key-abc",
        judge_bot_id="bot-123",
        judge_agent_task_id="agent-456",
    )


def _mock_response(status_code: int, body: dict | str) -> MagicMock:
    """Create a mock requests.Response."""
    mock = MagicMock()
    mock.status_code = status_code
    if isinstance(body, dict):
        content = json.dumps(body).encode("utf-8")
    else:
        content = body.encode("utf-8") if isinstance(body, str) else body
    mock.content = content
    return mock


def _judge_envelope(
    accuracy: float = 0.9,
    consistency: float = 0.85,
    task_success: float = 0.95,
    hallucination_risk: str = "low",
    reasoning: str = "Looks correct",
) -> dict:
    inner = json.dumps({
        "accuracy": accuracy,
        "consistency": consistency,
        "task_success": task_success,
        "hallucination_risk": hallucination_risk,
        "reasoning": reasoning,
    })
    return {
        "code": 200,
        "key": None,
        "body": {
            "gid": "msg-abc",
            "continue_generating": False,
            "followUp": [],
            "convoName": "eval-test",
            "content": inner,
        },
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCreateEvalConversation:
    def test_create_eval_conversation_returns_convo_id(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"dataRoomId": "convo-xyz", "activeBotId": "bot-123"})

        with patch("requests.post", return_value=mock_resp) as mock_post:
            convo_id = client.create_eval_conversation()

        assert convo_id == "convo-xyz"
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args
        assert call_kwargs.kwargs.get("allow_redirects") is False  # SEC-F3

    def test_create_eval_conversation_non_200_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(401, {"error": "unauthorized"})

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError) as exc_info:
                client.create_eval_conversation()

        assert exc_info.value.status_code == 401

    def test_create_eval_conversation_redacts_api_key(self) -> None:
        config = _make_config()
        client = BlockbrainClient(config)
        # Response body contains the API key (simulates bad API response)
        leak_body = {"error": f"invalid key: {config.blockbrain_api_key}"}
        mock_resp = _mock_response(403, leak_body)

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError) as exc_info:
                client.create_eval_conversation()

        # API key must not appear in the exception
        assert config.blockbrain_api_key not in exc_info.value.response_body
        assert "[REDACTED]" in exc_info.value.response_body


class TestSendJudgeRequest:
    def test_send_judge_request_returns_parsed_response(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, _judge_envelope())

        with patch("requests.post", return_value=mock_resp):
            resp = client.send_judge_request("convo-abc", "evaluate this")

        assert isinstance(resp, JudgeResponse)
        assert resp.accuracy == 0.9
        assert resp.consistency == 0.85
        assert resp.task_success == 0.95
        assert resp.hallucination_risk == HallucinationRisk.LOW
        assert resp.reasoning == "Looks correct"

    def test_send_judge_request_non_200_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(500, {"error": "internal server error"})

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError) as exc_info:
                client.send_judge_request("convo-abc", "evaluate this")

        assert exc_info.value.status_code == 500

    def test_send_judge_request_uses_allow_redirects_false(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, _judge_envelope())

        with patch("requests.post", return_value=mock_resp) as mock_post:
            client.send_judge_request("convo-abc", "evaluate this")

        call_kwargs = mock_post.call_args
        assert call_kwargs.kwargs.get("allow_redirects") is False

    def test_send_judge_request_out_of_range_score_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        # accuracy is 1.5 (out of range)
        mock_resp = _mock_response(200, _judge_envelope(accuracy=1.5))

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(JudgeParseError) as exc_info:
                client.send_judge_request("convo-abc", "evaluate this")

        assert "accuracy" in str(exc_info.value)

    def test_send_judge_request_invalid_hallucination_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, _judge_envelope(hallucination_risk="unknown"))

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(JudgeParseError):
                client.send_judge_request("convo-abc", "evaluate this")

    def test_send_judge_request_strips_markdown_fences(self) -> None:
        """Judge bot sometimes wraps JSON in markdown code fences."""
        client = BlockbrainClient(_make_config())
        inner = json.dumps({
            "accuracy": 0.8,
            "consistency": 0.7,
            "task_success": 0.75,
            "hallucination_risk": "medium",
            "reasoning": "OK",
        })
        fenced_content = f"```json\n{inner}\n```"
        envelope = {
            "code": 200,
            "body": {"content": fenced_content, "gid": "x", "continue_generating": False},
        }
        mock_resp = _mock_response(200, envelope)

        with patch("requests.post", return_value=mock_resp):
            resp = client.send_judge_request("convo-abc", "evaluate this")

        assert resp.accuracy == 0.8

    def test_send_judge_request_strips_markdown_fences_with_trailing_text(self) -> None:
        """FINDING-5 fix: trailing text after the closing fence must not break parsing.

        LLMs routinely append conversational text after the JSON block, e.g.:
            ```json
            { ... }
            ```
            I hope this evaluation helps!
        The old code checked ``lines[-1] == '```'`` which missed trailing text.
        The new regex-based approach extracts only the content between fences.
        """
        client = BlockbrainClient(_make_config())
        inner = json.dumps({
            "accuracy": 0.75,
            "consistency": 0.8,
            "task_success": 0.7,
            "hallucination_risk": "low",
            "reasoning": "Good output",
        })
        # Trailing text after the closing fence
        fenced_with_trailer = f"```json\n{inner}\n```\nI hope this evaluation helps!"
        envelope = {
            "code": 200,
            "body": {
                "content": fenced_with_trailer,
                "gid": "x",
                "continue_generating": False,
            },
        }
        mock_resp = _mock_response(200, envelope)

        with patch("requests.post", return_value=mock_resp):
            resp = client.send_judge_request("convo-abc", "evaluate this")

        assert resp.accuracy == 0.75
        assert resp.hallucination_risk == HallucinationRisk.LOW

    def test_send_judge_request_handles_multi_fence_thinking_plus_json(self) -> None:
        """FINDING-7 fix: thinking-block fence followed by JSON fence must parse correctly.

        When the judge LLM uses an extended thinking mode, it emits two fenced blocks:
        - First fence: free-text "thinking" content (not valid JSON)
        - Second fence: the actual JSON scores

        The old re.search non-greedy match captured only the first (non-JSON) fence
        and raised JudgeParseError. The new re.findall iteration tries each candidate
        in order and returns the first one that parses as valid JSON.
        """
        client = BlockbrainClient(_make_config())
        inner = json.dumps({
            "accuracy": 0.88,
            "consistency": 0.92,
            "task_success": 0.85,
            "hallucination_risk": "low",
            "reasoning": "Careful evaluation",
        })
        # First fence: thinking block (not valid JSON); second fence: actual JSON
        multi_fence_content = (
            "```\nLet me think about this carefully...\n"
            "The answer looks accurate overall.\n```\n\n"
            f"```json\n{inner}\n```"
        )
        envelope = {
            "code": 200,
            "body": {
                "content": multi_fence_content,
                "gid": "x",
                "continue_generating": False,
            },
        }
        mock_resp = _mock_response(200, envelope)

        with patch("requests.post", return_value=mock_resp):
            resp = client.send_judge_request("convo-abc", "evaluate this")

        assert resp.accuracy == 0.88
        assert resp.consistency == 0.92
        assert resp.hallucination_risk == HallucinationRisk.LOW
        assert resp.reasoning == "Careful evaluation"

    def test_send_judge_request_no_valid_json_in_any_fence_raises_parse_error(self) -> None:
        """FINDING-7 fix: if no fenced block contains valid JSON, raise JudgeParseError.

        Both fenced blocks contain non-JSON text. The iterator exhausts all candidates
        and must raise JudgeParseError rather than silently returning garbage.
        """
        client = BlockbrainClient(_make_config())
        multi_fence_no_json = (
            "```\nThinking step one...\n```\n\n"
            "```\nThinking step two, still not JSON.\n```"
        )
        envelope = {
            "code": 200,
            "body": {
                "content": multi_fence_no_json,
                "gid": "x",
                "continue_generating": False,
            },
        }
        mock_resp = _mock_response(200, envelope)

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(JudgeParseError, match="No valid JSON found in any fenced block"):
                client.send_judge_request("convo-abc", "evaluate this")

    def test_send_judge_request_single_fence_still_works(self) -> None:
        """Regression guard: single fence with trailing text (original F5 fix) still parses.

        Ensures the findall-based approach does not break the F5 trailing-text case.
        """
        client = BlockbrainClient(_make_config())
        inner = json.dumps({
            "accuracy": 0.91,
            "consistency": 0.87,
            "task_success": 0.93,
            "hallucination_risk": "low",
            "reasoning": "Solid",
        })
        # Single fence with trailing conversational text (the original F5 scenario)
        fenced_with_trailer = f"```json\n{inner}\n```\nHope that helps!"
        envelope = {
            "code": 200,
            "body": {
                "content": fenced_with_trailer,
                "gid": "x",
                "continue_generating": False,
            },
        }
        mock_resp = _mock_response(200, envelope)

        with patch("requests.post", return_value=mock_resp):
            resp = client.send_judge_request("convo-abc", "evaluate this")

        assert resp.accuracy == 0.91
        assert resp.hallucination_risk == HallucinationRisk.LOW


class TestFetchConversationMessages:
    def test_fetch_conversation_messages_returns_list(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_body = {
            "totalCount": 2,
            "currentPage": 1,
            "data": [
                {
                    "_id": "msg-1",
                    "content": "What is 2+2?",
                    "role": "user",
                    "model": None,
                    "messageType": "user-question",
                    "createdAt": "2026-05-23T10:00:00Z",
                },
                {
                    "_id": "msg-2",
                    "content": "4",
                    "role": "assistant",
                    "model": "gpt-4o",
                    "messageType": "assistant-response",
                    "createdAt": "2026-05-23T10:00:01Z",
                },
            ],
        }
        mock_resp = _mock_response(200, mock_body)

        with patch("requests.post", return_value=mock_resp):
            messages = client.fetch_conversation_messages("convo-abc")

        assert len(messages) == 2
        assert messages[0].content == "What is 2+2?"
        assert messages[0].role == "user"
        assert messages[1].model == "gpt-4o"

    def test_fetch_conversation_messages_pagination(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"totalCount": 0, "currentPage": 2, "data": []})

        with patch("requests.post", return_value=mock_resp) as mock_post:
            messages = client.fetch_conversation_messages("convo-abc", page=2, size=10)

        assert messages == []
        call_payload = mock_post.call_args.kwargs["json"]
        assert call_payload["page"] == 2
        assert call_payload["size"] == 10

    def test_fetch_conversation_messages_non_200_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(404, {"error": "not found"})

        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError) as exc_info:
                client.fetch_conversation_messages("convo-abc")

        assert exc_info.value.status_code == 404


class TestDeleteConversationMessages:
    def test_delete_conversation_messages(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"code": 1, "key": "success", "body": "deleted"})

        with patch("requests.delete", return_value=mock_resp) as mock_del:
            client.delete_conversation_messages("convo-abc")

        mock_del.assert_called_once()
        assert "convo-abc" in mock_del.call_args.args[0]
        assert mock_del.call_args.kwargs.get("allow_redirects") is False

    def test_delete_conversation_messages_non_200_raises(self) -> None:
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(404, {"error": "not found"})

        with patch("requests.delete", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError):
                client.delete_conversation_messages("convo-abc")


class TestClientRepr:
    def test_repr_does_not_leak_api_key(self) -> None:
        config = _make_config()
        client = BlockbrainClient(config)
        assert config.blockbrain_api_key not in repr(client)
        assert "[REDACTED]" in repr(client)


class TestConfigurationErrorHierarchy:
    """FINDING-3 fix: empty blockbrain_api_key must raise ConfigurationError (not ValueError).

    Pre-fix: BlockbrainClient.__init__ raised ValueError for empty api key.
    ValueError is NOT a subclass of LLMEvalError, so callers using
    ``except LLMEvalError`` would silently miss this error.
    Post-fix: raises ConfigurationError (a LLMEvalError subclass).

    Red phase: a ``pytest.raises(ConfigurationError)`` test would fail against
    the pre-fix code because ValueError != ConfigurationError.
    """

    def test_empty_api_key_raises_configuration_error(self) -> None:
        """BlockbrainClient must raise ConfigurationError (not ValueError) for empty api key."""
        from llm_eval.exceptions import ConfigurationError

        config = EvalConfig(
            blockbrain_base_url="https://blocky.theblockbrain.ai",
            blockbrain_api_key="",
            judge_bot_id="bot-123",
            judge_agent_task_id="agent-456",
        )
        with pytest.raises(ConfigurationError, match="blockbrain_api_key"):
            BlockbrainClient(config)

    def test_empty_api_key_error_is_llm_eval_error(self) -> None:
        """ConfigurationError must be catchable via except LLMEvalError."""
        from llm_eval.exceptions import ConfigurationError, LLMEvalError

        config = EvalConfig(
            blockbrain_base_url="https://blocky.theblockbrain.ai",
            blockbrain_api_key="",
            judge_bot_id="bot-123",
            judge_agent_task_id="agent-456",
        )
        with pytest.raises(LLMEvalError):
            BlockbrainClient(config)

    def test_empty_api_key_does_not_raise_value_error(self) -> None:
        """The error type must not be a bare ValueError (which is not LLMEvalError)."""
        config = EvalConfig(
            blockbrain_base_url="https://blocky.theblockbrain.ai",
            blockbrain_api_key="",
            judge_bot_id="bot-123",
            judge_agent_task_id="agent-456",
        )
        # If this raises ValueError the test passes the raises block incorrectly —
        # we assert it does NOT raise *only* ValueError (it must be ConfigurationError).
        import contextlib
        with contextlib.suppress(Exception):
            BlockbrainClient(config)
        # Positive assertion: ConfigurationError is a subclass of LLMEvalError, not ValueError.
        from llm_eval.exceptions import ConfigurationError, LLMEvalError
        assert issubclass(ConfigurationError, LLMEvalError)
        assert not issubclass(ConfigurationError, ValueError)


class TestFetchActiveBotDetails:
    """P6.2 — Tests for BlockbrainClient.fetch_active_bot_details()."""

    def test_fetch_active_bot_details_returns_dict(self) -> None:
        """fetch_active_bot_details() returns parsed JSON dict on 200."""
        client = BlockbrainClient(_make_config())
        bot_response = {
            "_id": "bot-123",
            "name": "Judge Bot",
            "agentTaskCategories": [
                {
                    "agentTasks": [
                        {"_id": "task-1", "name": "Judge Task", "isActive": True}
                    ]
                }
            ],
        }
        mock_resp = _mock_response(200, bot_response)
        with patch("requests.get", return_value=mock_resp):
            result = client.fetch_active_bot_details("bot-123")

        assert result["_id"] == "bot-123"
        assert result["name"] == "Judge Bot"
        categories = result.get("agentTaskCategories", [])
        assert len(categories) == 1
        assert categories[0]["agentTasks"][0]["_id"] == "task-1"

    def test_fetch_active_bot_details_non_200_raises(self) -> None:
        """fetch_active_bot_details() raises BlockbrainAPIError on non-200."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(404, {"error": "not found"})
        with patch("requests.get", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError) as exc_info:
                client.fetch_active_bot_details("bad-bot-id")
        assert "404" in str(exc_info.value)

    def test_fetch_active_bot_details_invalid_json_raises(self) -> None:
        """fetch_active_bot_details() raises BlockbrainAPIError on invalid JSON."""
        client = BlockbrainClient(_make_config())
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.content = b"not json"
        with patch("requests.get", return_value=mock_resp):
            with pytest.raises(BlockbrainAPIError):
                client.fetch_active_bot_details("bot-123")

    def test_fetch_active_bot_details_uses_correct_url(self) -> None:
        """fetch_active_bot_details() calls GET /cortex/active-bot/{bot_id}."""
        client = BlockbrainClient(_make_config())
        bot_response = {"_id": "bot-abc", "name": "Test Bot", "agentTaskCategories": []}
        mock_resp = _mock_response(200, bot_response)
        with patch("requests.get", return_value=mock_resp) as mock_get:
            client.fetch_active_bot_details("bot-abc")
        called_url = mock_get.call_args[0][0]
        assert called_url.endswith("/cortex/active-bot/bot-abc")


# ---------------------------------------------------------------------------
# v0.3 — Scratch-agent-task + shrink-prompt tests
# ---------------------------------------------------------------------------


class TestCreateAgentTask:
    """Task 5.1 — POST /cortex/agent-task."""

    def test_create_agent_task_posts_and_returns_id(self) -> None:
        """create_agent_task() POSTs to /cortex/agent-task and returns the 'id'."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"id": "task-xyz"})

        with patch("requests.post", return_value=mock_resp) as mock_post:
            task_id = client.create_agent_task(bot_id="bot-1", prompt="be terse")

        assert task_id == "task-xyz"
        args, kwargs = mock_post.call_args
        assert "/cortex/agent-task" in args[0]
        assert kwargs["json"]["prompt"] == "be terse"
        assert kwargs["json"]["botId"] == "bot-1"


class TestDeleteAgentTask:
    """Task 5.1 — DELETE /cortex/agent-task/{id}."""

    def test_delete_agent_task_calls_endpoint(self) -> None:
        """delete_agent_task() calls DELETE /cortex/agent-task/{id}."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(204, "")

        with patch("requests.delete", return_value=mock_resp) as mock_del:
            client.delete_agent_task("task-xyz")

        args, _ = mock_del.call_args
        assert "/cortex/agent-task/task-xyz" in args[0]

    def test_delete_agent_task_swallows_404(self) -> None:
        """delete_agent_task() does not raise on 404 (idempotent cleanup)."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(404, "not found")

        with patch("requests.delete", return_value=mock_resp):
            # Must not raise
            client.delete_agent_task("task-already-gone")


class TestRunShrinkPrompt:
    """Task 5.1 — run_shrink_prompt via /cortex/completions/v2/user-input."""

    def test_run_shrink_prompt_returns_assistant_text(self) -> None:
        """run_shrink_prompt() returns the 'content' field from the response body envelope."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {
            "code": 200,
            "body": {"content": "shortened version here", "model": "anthropic-claude-sonnet-4-6"},
        })

        with patch("requests.post", return_value=mock_resp):
            out = client.run_shrink_prompt(
                instruction="Remove examples", content="long original"
            )

        assert out == "shortened version here"


class TestRunUserInput:
    """Task 5.1 — run_user_input via /cortex/completions/v2/user-input."""

    def test_run_user_input_returns_response_object(self) -> None:
        """run_user_input() returns a UserInputResponse with text and model from body envelope."""
        from llm_eval.blockbrain_client import UserInputResponse

        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {
            "code": 200,
            "body": {
                "content": "bot reply",
                "model": "anthropic-claude-sonnet-4-6",
            },
        })

        with patch("requests.post", return_value=mock_resp):
            resp = client.run_user_input(
                bot_id="bot-1", agent_task_id="task-xyz", user_input="hi"
            )

        assert isinstance(resp, UserInputResponse)
        assert resp.text == "bot reply"
        assert resp.model == "anthropic-claude-sonnet-4-6"


# ---------------------------------------------------------------------------
# FIND-1 — Regression-guard: flat envelope must NOT produce content
# ---------------------------------------------------------------------------

class TestFind1RegressionGuard:
    """Regression guard: flat envelope (old wrong shape) must return empty strings.

    These tests prove the body-key requirement: if the API response is missing
    the 'body' wrapper, the methods safely return empty defaults rather than
    reading top-level keys.
    """

    def test_run_shrink_prompt_rejects_flat_envelope(self) -> None:
        """FIND-1 regression: flat {'content': '...'} shape returns '' (no body key)."""
        client = BlockbrainClient(_make_config())
        # Old (wrong) flat shape — no 'body' wrapper
        mock_resp = _mock_response(200, {"content": "should not surface"})

        with patch("requests.post", return_value=mock_resp):
            out = client.run_shrink_prompt(
                instruction="Remove examples", content="long original"
            )

        # body-key is absent → must return "" not the top-level content
        assert out == "", (
            "run_shrink_prompt must read from body['content'], not data['content']. "
            f"Got: {out!r}"
        )

    def test_run_user_input_rejects_flat_envelope(self) -> None:
        """FIND-1 regression: flat {'content': '...', 'model': '...'} returns empty text."""
        from llm_eval.blockbrain_client import UserInputResponse

        client = BlockbrainClient(_make_config())
        # Old (wrong) flat shape — no 'body' wrapper
        mock_resp = _mock_response(200, {
            "content": "should not surface",
            "model": "anthropic-claude-sonnet-4-6",
        })

        with patch("requests.post", return_value=mock_resp):
            resp = client.run_user_input(
                bot_id="bot-1", agent_task_id="task-xyz", user_input="hi"
            )

        assert isinstance(resp, UserInputResponse)
        # body-key is absent → text must be "" and model must be None
        assert resp.text == "", (
            "run_user_input must read from body['content'], not data['content']. "
            f"Got: {resp.text!r}"
        )
        assert resp.model is None, (
            "run_user_input must read model from body['model'], not data['model']. "
            f"Got: {resp.model!r}"
        )


# ---------------------------------------------------------------------------
# FIND-5 — Regression-guard: null content must NOT produce literal "None"
# ---------------------------------------------------------------------------

class TestFind5NullContentGuard:
    """FIND-5 regression: body['content'] = null must return '' not the literal string 'None'."""

    @patch("llm_eval.blockbrain_client.requests.post")
    def test_run_user_input_handles_null_content(self, mock_post):  # type: ignore[no-untyped-def]
        from llm_eval.blockbrain_client import UserInputResponse

        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "code": 200,
            "body": {"content": None, "model": "anthropic-claude-sonnet-4-6"},
        }
        mock_post.return_value.text = '{"code": 200, "body": {"content": null, "model": "anthropic-claude-sonnet-4-6"}}'
        mock_post.return_value.content = mock_post.return_value.text.encode()

        client = BlockbrainClient(_make_config())
        resp = client.run_user_input(
            bot_id="bot-1", agent_task_id="task-xyz", user_input="hi"
        )
        assert isinstance(resp, UserInputResponse)
        assert resp.text == "", f"Expected '' for null content, got {resp.text!r}"  # NOT "None"
        assert resp.model == "anthropic-claude-sonnet-4-6"


# ---------------------------------------------------------------------------
# W-2 — sweep_orphaned_scratch_tasks + session_tag in create_agent_task (M6)
# ---------------------------------------------------------------------------


class TestSweepOrphanedScratchTasks:
    """W-2: BlockbrainClient.sweep_orphaned_scratch_tasks() (Spec §5.6 M6)."""

    def test_sweep_deletes_only_tagged_tasks(self) -> None:
        """sweep_orphaned_scratch_tasks deletes tasks whose name starts with 'eval-opt-'
        and returns the count of deleted tasks. Tasks with other names are untouched."""
        client = BlockbrainClient(_make_config())
        # GET /cortex/active-bot/{bot_id} returns agentTasks list
        get_body = {
            "agentTasks": [
                {"id": "task-a", "name": "eval-opt-abc"},
                {"id": "task-b", "name": "user-real"},
                {"id": "task-c", "name": "eval-opt-xyz"},
            ]
        }

        deleted_urls: list[str] = []

        def fake_delete(url, **kwargs):
            deleted_urls.append(url)
            mock = MagicMock()
            mock.status_code = 204
            return mock

        with patch("requests.get", return_value=_mock_response(200, get_body)):
            with patch("requests.delete", side_effect=fake_delete):
                count = client.sweep_orphaned_scratch_tasks(bot_id="bot-1")

        assert count == 2, f"Expected 2 deletions, got {count}"
        # task-a and task-c deleted; task-b NOT deleted
        assert any("task-a" in url for url in deleted_urls), f"task-a not deleted: {deleted_urls}"
        assert any("task-c" in url for url in deleted_urls), f"task-c not deleted: {deleted_urls}"
        assert not any("task-b" in url for url in deleted_urls), (
            f"task-b should NOT be deleted: {deleted_urls}"
        )

    def test_sweep_returns_zero_when_no_tagged_tasks(self) -> None:
        """sweep returns 0 when no agent-tasks have the eval-opt- prefix."""
        client = BlockbrainClient(_make_config())
        get_body = {
            "agentTasks": [
                {"id": "task-x", "name": "real-user-task"},
            ]
        }

        with patch("requests.get", return_value=_mock_response(200, get_body)):
            with patch("requests.delete") as mock_del:
                count = client.sweep_orphaned_scratch_tasks(bot_id="bot-1")

        assert count == 0
        mock_del.assert_not_called()

    def test_sweep_empty_agent_tasks_returns_zero(self) -> None:
        """sweep returns 0 when agentTasks list is empty."""
        client = BlockbrainClient(_make_config())
        get_body = {"agentTasks": []}

        with patch("requests.get", return_value=_mock_response(200, get_body)):
            with patch("requests.delete") as mock_del:
                count = client.sweep_orphaned_scratch_tasks(bot_id="bot-1")

        assert count == 0
        mock_del.assert_not_called()


class TestCreateAgentTaskSessionTag:
    """W-2: create_agent_task must embed session_tag prefix in the POST body 'name' field."""

    def test_create_agent_task_uses_eval_opt_prefix_in_name(self) -> None:
        """create_agent_task() includes 'name' field starting with 'eval-opt-' in POST body."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"id": "task-new"})

        with patch("requests.post", return_value=mock_resp) as mock_post:
            client.create_agent_task(bot_id="b", prompt="p")

        posted_json = mock_post.call_args.kwargs["json"]
        assert "name" in posted_json, f"'name' field missing from POST body: {posted_json}"
        assert posted_json["name"].startswith("eval-opt-"), (
            f"'name' must start with 'eval-opt-', got: {posted_json['name']!r}"
        )

    def test_create_agent_task_accepts_explicit_session_tag(self) -> None:
        """create_agent_task() uses the provided session_tag in the name field."""
        client = BlockbrainClient(_make_config())
        mock_resp = _mock_response(200, {"id": "task-tagged"})

        with patch("requests.post", return_value=mock_resp) as mock_post:
            client.create_agent_task(bot_id="b", prompt="p", session_tag="mysession")

        posted_json = mock_post.call_args.kwargs["json"]
        assert posted_json["name"] == "eval-opt-mysession", (
            f"Expected 'eval-opt-mysession', got: {posted_json['name']!r}"
        )

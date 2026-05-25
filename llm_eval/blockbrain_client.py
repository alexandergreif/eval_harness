"""
HTTP client for the Blockbrain Cortex API.

All methods are synchronous (requests library).

Security hardening applied:
  - SEC-F1: API key stored in _api_key; __repr__ redacts it; response_body sanitized
  - SEC-F3: allow_redirects=False on all HTTP calls
  - SEC-F4: timeout=(60, 120) default, configurable via EvalConfig.http_timeout
  - SEC-F6: 64KB response body cap before JSON parsing; out-of-range scores rejected
  - SEC-F8: cleanup in finally block (called by runner.py)

NOTE: delete_conversation_messages (cleanup) MUST be called from a finally: block
in the runner so eval data is cleaned up even on judge parse failures.
"""
from __future__ import annotations

import atexit
import json
import re
import uuid
from dataclasses import dataclass
from typing import Any

import requests

from llm_eval.config import EvalConfig
from llm_eval.exceptions import BlockbrainAPIError, ConfigurationError, JudgeParseError
from llm_eval.types import HallucinationRisk

# ---------------------------------------------------------------------------
# Response dataclasses
# ---------------------------------------------------------------------------

_MAX_RESPONSE_BYTES = 64 * 1024  # SEC-F6: 64KB cap


@dataclass
class BlockbrainMessage:
    """A single message from a Cortex conversation."""
    id: str
    content: str
    role: str              # "user" | "assistant"
    model: str | None
    message_type: str      # "user-question" | "assistant-greeting" | etc.
    created_at: str        # ISO 8601


@dataclass
class JudgeResponse:
    """Parsed response from the Judge-Bot."""
    raw_content: str       # full text returned by the bot
    accuracy: float
    consistency: float
    task_success: float
    hallucination_risk: HallucinationRisk
    reasoning: str


@dataclass
class UserInputResponse:
    """Parsed response from POST /cortex/completions/v2/user-input (v0.3)."""
    text: str
    model: str | None
    raw: dict


# ---------------------------------------------------------------------------
# BlockbrainClient
# ---------------------------------------------------------------------------

_VALID_HALLUCINATION_RISKS = frozenset(r.value for r in HallucinationRisk)


class BlockbrainClient:
    """HTTP client for Blockbrain Cortex API.

    All methods are synchronous (requests library).

    Security notes:
      - _api_key is private and redacted from __repr__/__str__.
      - All HTTP calls use allow_redirects=False (SEC-F3).
      - All HTTP calls have a configurable timeout (SEC-F4).
      - Response bodies are capped at 64KB before parsing (SEC-F6).
    """

    def __init__(self, config: EvalConfig) -> None:
        """Initialize with EvalConfig.

        Raises:
            ConfigurationError: If blockbrain_api_key is empty.
        """
        if not config.blockbrain_api_key:
            raise ConfigurationError("EvalConfig.blockbrain_api_key must not be empty.")

        self._base_url = config.blockbrain_base_url.rstrip("/")
        self._api_key = config.blockbrain_api_key
        self._judge_bot_id = config.judge_bot_id
        self._judge_agent_task_id = config.judge_agent_task_id
        self._timeout = config.http_timeout
        # v0.3 — shrink-bot (optional; falls back to judge bot/task if unset)
        self._shrink_bot_id = config.shrink_bot_id
        self._shrink_agent_task_id = config.shrink_agent_task_id

    def __repr__(self) -> str:
        """SEC-F1: API key is NEVER included in repr."""
        return (
            f"BlockbrainClient(base_url={self._base_url!r}, "
            f"judge_bot_id={self._judge_bot_id!r}, "
            f"api_key=[REDACTED])"
        )

    # ---------------------------------------------------------------------------
    # Private helpers
    # ---------------------------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "User-Agent": "llm-eval/0.1.0",
        }

    def _redact(self, text: str) -> str:
        """SEC-F1: Replace occurrences of API key in text with [REDACTED]."""
        if self._api_key and self._api_key in text:
            return text.replace(self._api_key, "[REDACTED]")
        return text

    def _read_body(self, response: requests.Response) -> str:
        """SEC-F6: Read response body with 64KB cap."""
        content = response.content
        if len(content) > _MAX_RESPONSE_BYTES:
            raise JudgeParseError(
                f"Response exceeded maximum size of {_MAX_RESPONSE_BYTES} bytes "
                f"(got {len(content)} bytes)"
            )
        return content.decode("utf-8", errors="replace")

    def _raise_for_status(
        self,
        response: requests.Response,
        context: str,
    ) -> None:
        """Raise BlockbrainAPIError for non-2xx responses."""
        if response.status_code == 200:
            return
        # SEC-F1: redact API key from body before storing in exception
        try:
            raw_body = response.content[:_MAX_RESPONSE_BYTES].decode("utf-8", errors="replace")
        except Exception:
            raw_body = ""
        safe_body = self._redact(raw_body)
        raise BlockbrainAPIError(
            status_code=response.status_code,
            message=f"{context} returned HTTP {response.status_code}",
            response_body=safe_body,
        )

    def _raise_for_http(
        self,
        response: requests.Response,
        op: str,
    ) -> None:
        """Alias for _raise_for_status that accepts 2xx codes (200, 201, 204).

        Used by v0.3 methods which may receive 201/204 (create/delete).
        """
        if response.status_code in (200, 201, 204):
            return
        try:
            raw_body = response.content[:_MAX_RESPONSE_BYTES].decode("utf-8", errors="replace")
        except Exception:
            raw_body = ""
        safe_body = self._redact(raw_body)
        raise BlockbrainAPIError(
            status_code=response.status_code,
            message=f"{op} returned HTTP {response.status_code}",
            response_body=safe_body,
        )

    def _safe_json(self, response: requests.Response) -> dict[str, Any]:
        """Read and parse JSON body, raising BlockbrainAPIError on failure."""
        body = self._read_body(response)
        try:
            data: dict[str, Any] = json.loads(body)
        except json.JSONDecodeError as exc:
            raise BlockbrainAPIError(
                status_code=response.status_code,
                message=f"_safe_json: invalid JSON — {exc}",
                response_body=self._redact(body[:256]),
            ) from exc
        return data

    # ---------------------------------------------------------------------------
    # Public API methods
    # ---------------------------------------------------------------------------

    def create_eval_conversation(self) -> str:
        """Create an ephemeral eval conversation (data room).

        POST /cortex/active-bot/{judge_bot_id}/convo
        Body: {"convoName": "eval-<uuid>", "isTemporary": true}

        Returns:
            convo_id (str) — the dataRoomId from the response.

        Raises:
            BlockbrainAPIError: On non-200 HTTP response.
        """
        url = f"{self._base_url}/cortex/active-bot/{self._judge_bot_id}/convo"
        payload = {
            "convoName": f"eval-{uuid.uuid4()}",
            "isTemporary": True,
        }
        response = requests.post(
            url,
            json=payload,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(response, "create_eval_conversation")

        body = self._read_body(response)
        try:
            data: dict[str, Any] = json.loads(body)
        except json.JSONDecodeError as exc:
            raise BlockbrainAPIError(
                status_code=response.status_code,
                message=f"create_eval_conversation: invalid JSON response — {exc}",
                response_body=self._redact(body[:256]),
            ) from exc

        convo_id: str | None = data.get("dataRoomId")
        if not convo_id:
            raise BlockbrainAPIError(
                status_code=response.status_code,
                message="create_eval_conversation: 'dataRoomId' missing from response",
                response_body=self._redact(body[:256]),
            )
        return convo_id

    def send_judge_request(
        self,
        convo_id: str,
        content: str,
        session_id: str | None = None,
    ) -> JudgeResponse:
        """Send the judge prompt and parse the structured response.

        POST /cortex/completions/v2/user-input

        The content field must be a fully-formed judge prompt (built by judge.py).

        Args:
            convo_id: The ephemeral eval conversation ID.
            content: Judge prompt content (built by build_judge_prompt()).
            session_id: Optional session UUID; generated if not provided.

        Returns:
            JudgeResponse parsed from the bot's JSON output.

        Raises:
            BlockbrainAPIError: On non-200 HTTP response.
            JudgeParseError: On unparseable or invalid response body.
        """
        url = f"{self._base_url}/cortex/completions/v2/user-input"
        payload = {
            "content": content,
            "actionType": "direct-agent",
            "agentTaskId": self._judge_agent_task_id,
            "convoId": convo_id,
            "sessionId": session_id or str(uuid.uuid4()),
            "messageType": "user-question",
            "enableStreaming": False,
        }
        response = requests.post(
            url,
            json=payload,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(response, "send_judge_request")

        raw_body = self._read_body(response)
        return self._parse_judge_response(raw_body)

    def fetch_conversation_messages(
        self,
        convo_id: str,
        page: int = 1,
        size: int = 50,
    ) -> list[BlockbrainMessage]:
        """Fetch messages from an existing Cortex conversation.

        POST /cortex/message/list

        Args:
            convo_id: Cortex conversation ID.
            page: 1-based page number (default: 1).
            size: Page size (default: 50).

        Returns:
            List of BlockbrainMessage from the conversation.

        Raises:
            BlockbrainAPIError: On non-200 HTTP response.
        """
        url = f"{self._base_url}/cortex/message/list"
        payload = {
            "convoId": convo_id,
            "page": page,
            "size": size,
        }
        response = requests.post(
            url,
            json=payload,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(response, "fetch_conversation_messages")

        body = self._read_body(response)
        try:
            data: dict[str, Any] = json.loads(body)
        except json.JSONDecodeError as exc:
            raise BlockbrainAPIError(
                status_code=response.status_code,
                message=f"fetch_conversation_messages: invalid JSON — {exc}",
                response_body=self._redact(body[:256]),
            ) from exc

        messages_raw: list[dict[str, Any]] = data.get("data", [])
        return [
            BlockbrainMessage(
                id=msg.get("_id", ""),
                content=msg.get("content", ""),
                role=msg.get("role", ""),
                model=msg.get("model"),
                message_type=msg.get("messageType", ""),
                created_at=msg.get("createdAt", ""),
            )
            for msg in messages_raw
        ]

    def delete_conversation_messages(self, convo_id: str) -> None:
        """Delete all messages from an ephemeral eval conversation.

        DELETE /cortex/conversation/{convo_id}/messages

        This MUST be called from a finally: block in the runner to ensure
        cleanup even when parse failures occur (SEC-F8).

        Raises:
            BlockbrainAPIError: On non-200 HTTP response.
        """
        url = f"{self._base_url}/cortex/conversation/{convo_id}/messages"
        response = requests.delete(
            url,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(response, "delete_conversation_messages")

    def fetch_active_bot_details(self, bot_id: str) -> dict[str, Any]:
        """Fetch details for a single bot by ID.

        GET /cortex/active-bot/{bot_id}

        Returns the full bot detail response as a dict. Used by the UI to
        populate agent-task dropdowns. The response includes:
            agentTaskCategories[].agentTasks[]:
              - _id: agent task ID
              - name: display name
              - description: task description
              - isActive: whether the task is active

        Args:
            bot_id: The Blockbrain bot ID to fetch.

        Returns:
            Full response body as a dict.

        Raises:
            BlockbrainAPIError: On non-200 or network failure.
        """
        url = f"{self._base_url}/cortex/active-bot/{bot_id}"
        response = requests.get(
            url,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(response, "fetch_active_bot_details")

        body = self._read_body(response)
        try:
            data: dict[str, Any] = json.loads(body)
        except json.JSONDecodeError as exc:
            raise BlockbrainAPIError(
                status_code=response.status_code,
                message=f"fetch_active_bot_details: invalid JSON response — {exc}",
                response_body=self._redact(body[:256]),
            ) from exc
        return data

    # ---------------------------------------------------------------------------
    # v0.3 — Scratch-agent-task + shrink-prompt support
    # ---------------------------------------------------------------------------

    def create_agent_task(
        self,
        *,
        bot_id: str,
        prompt: str,
        session_tag: str | None = None,
    ) -> str:
        """POST /cortex/agent-task. Returns the new agent_task_id.

        Used by PromptEvalHarness to create a scratch agent-task per variant.
        The task MUST be deleted in a finally: block (see DEC-9 scratch-agent-task pattern).

        The task's 'name' field is set to 'eval-opt-{session_tag}' when session_tag
        is provided, or 'eval-opt-{uuid8}' when not. This prefix enables
        sweep_orphaned_scratch_tasks (M6) to identify and clean up stranded tasks.

        Args:
            bot_id: The AUT bot to attach the task to.
            prompt: The variant system prompt to test.
            session_tag: Optional session-UUID prefix for the task name. Auto-generated
                from a short UUID fragment if not provided.

        Returns:
            agent_task_id (str) — the 'id' from the response body.

        Raises:
            BlockbrainAPIError: On non-2xx HTTP response or missing 'id' field.
        """
        url = f"{self._base_url}/cortex/agent-task"
        tag = session_tag if session_tag is not None else uuid.uuid4().hex[:8]
        body = {
            "botId": bot_id,
            "prompt": prompt,
            "name": f"eval-opt-{tag}",
        }
        resp = requests.post(
            url,
            headers=self._headers(),
            json=body,
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_http(resp, op="create_agent_task")
        data = self._safe_json(resp)
        task_id = data.get("id")
        if not isinstance(task_id, str):
            raise BlockbrainAPIError(
                status_code=resp.status_code,
                message="create_agent_task: missing 'id' in response body",
                response_body=self._redact(str(data)[:256]),
            )
        return task_id

    def sweep_orphaned_scratch_tasks(
        self,
        *,
        bot_id: str,
        session_tag_prefix: str = "eval-opt-",
    ) -> int:
        """M6: List agent-tasks for bot_id whose name starts with session_tag_prefix,
        delete each. Returns the count of deleted tasks.

        Called at ParetoOptimizer.optimize() start AND at process atexit (registered
        by ParetoOptimizer.set_sweep_client). This prevents leftover scratch state
        from prior runs from influencing subsequent optimization runs (Anthropic-warning
        mitigation: leftover agent-task state can grant unfair advantage to later variants).

        Implementation:
          1. GET /cortex/active-bot/{bot_id} → parse agentTasks list.
          2. Filter tasks whose name starts with session_tag_prefix.
          3. DELETE each matching task (idempotent — 404 silently swallowed).
          4. Return count of tasks deleted.

        Args:
            bot_id: The Blockbrain bot whose agent-tasks to sweep.
            session_tag_prefix: Name prefix identifying scratch tasks. Default 'eval-opt-'.

        Returns:
            int — count of tasks deleted.

        Raises:
            BlockbrainAPIError: On non-200 GET response.
        """
        url = f"{self._base_url}/cortex/active-bot/{bot_id}"
        resp = requests.get(
            url,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_status(resp, "sweep_orphaned_scratch_tasks")

        data = self._safe_json(resp)
        agent_tasks: list[dict] = data.get("agentTasks", [])

        deleted = 0
        for task in agent_tasks:
            name: str = task.get("name", "") or ""
            task_id: str = task.get("id", "") or ""
            if name.startswith(session_tag_prefix) and task_id:
                try:
                    self.delete_agent_task(task_id)
                    deleted += 1
                except Exception:
                    # Best-effort sweep: log but do not abort on individual delete failure.
                    pass
        return deleted

    def delete_agent_task(self, agent_task_id: str) -> None:
        """DELETE /cortex/agent-task/{id}.

        Idempotent: 404 is silently swallowed so cleanup always succeeds.
        This MUST be called from a finally: block in the harness (SEC-F8 pattern).

        Raises:
            BlockbrainAPIError: On non-2xx/non-404 HTTP response.
        """
        url = f"{self._base_url}/cortex/agent-task/{agent_task_id}"
        resp = requests.delete(
            url,
            headers=self._headers(),
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        if resp.status_code in (200, 204, 404):
            return
        self._raise_for_http(resp, op="delete_agent_task")

    def run_shrink_prompt(self, *, instruction: str, content: str) -> str:
        """Invoke the Optimizer-LLM (Haiku) to shrink a piece of text.

        Uses the shrink-bot configured via BLOCKBRAIN_SHRINK_BOT_ID +
        BLOCKBRAIN_SHRINK_AGENT_TASK_ID env vars. Falls back to the judge
        bot/task if those are not set.

        Args:
            instruction: The shrink instruction (from _SHRINK_INSTRUCTIONS).
            content: The text to shrink.

        Returns:
            The assistant response text (may be empty string on parse failure).

        Raises:
            BlockbrainAPIError: On non-2xx HTTP response.
        """
        bot_id = self._shrink_bot_id or self._judge_bot_id
        task_id = self._shrink_agent_task_id or self._judge_agent_task_id
        url = f"{self._base_url}/cortex/completions/v2/user-input"
        body = {
            "botId": bot_id,
            "agentTaskId": task_id,
            "content": f"{instruction}\n\n<text>{content}</text>",
            "actionType": "direct-agent",
            "enableStreaming": False,
        }
        resp = requests.post(
            url,
            headers=self._headers(),
            json=body,
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_http(resp, op="run_shrink_prompt")
        data = self._safe_json(resp)
        body = data.get("body", {})
        if not isinstance(body, dict):
            body = {}
        out = body.get("content", "")
        return out if isinstance(out, str) else ""

    def run_user_input(
        self,
        *,
        bot_id: str,
        agent_task_id: str,
        user_input: str,
    ) -> UserInputResponse:
        """POST /cortex/completions/v2/user-input using a specific agent task.

        Used by PromptEvalHarness to send a test query through a scratch task.

        Args:
            bot_id: The AUT bot ID.
            agent_task_id: The scratch agent task ID (created by create_agent_task).
            user_input: The test query text.

        Returns:
            UserInputResponse with text, model, and raw response dict.

        Raises:
            BlockbrainAPIError: On non-2xx HTTP response.
        """
        url = f"{self._base_url}/cortex/completions/v2/user-input"
        body = {
            "botId": bot_id,
            "agentTaskId": agent_task_id,
            "content": user_input,
            "actionType": "direct-agent",
            "enableStreaming": False,
        }
        resp = requests.post(
            url,
            headers=self._headers(),
            json=body,
            timeout=self._timeout,
            allow_redirects=False,  # SEC-F3
        )
        self._raise_for_http(resp, op="run_user_input")
        data = self._safe_json(resp)
        body = data.get("body", {})
        if not isinstance(body, dict):
            body = {}
        _content = body.get("content")
        _model = body.get("model")
        return UserInputResponse(
            text=_content if isinstance(_content, str) else "",
            model=_model if isinstance(_model, str) and _model else None,
            raw=data,
        )

    # ---------------------------------------------------------------------------
    # Judge response parsing
    # ---------------------------------------------------------------------------

    def _parse_judge_response(self, raw_body: str) -> JudgeResponse:
        """Parse the Blockbrain v2 response envelope and extract judge scores.

        Expected envelope:
        {
            "code": 200,
            "body": {
                "content": "<JSON string with judge scores>"
            }
        }

        The inner content field may be a raw JSON string or wrapped in markdown
        code fences (```json ... ```). We strip those if present.

        Raises:
            JudgeParseError: If the response cannot be parsed or scores are invalid.
        """
        # Parse outer envelope
        try:
            envelope: dict[str, Any] = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise JudgeParseError(
                f"Failed to parse Blockbrain response envelope as JSON: {exc}"
            ) from exc

        body_section = envelope.get("body", {})
        if not isinstance(body_section, dict):
            raise JudgeParseError(
                "Blockbrain response missing 'body' dict section"
            )

        raw_content: str = body_section.get("content", "")
        if not raw_content:
            raise JudgeParseError("Blockbrain response 'body.content' is empty")

        # Strip markdown code fences if present.
        # FINDING-5 fix: use regex to find the content between fences, ignoring
        # trailing text after the closing fence.
        # FINDING-7 fix: use re.findall to collect ALL fenced blocks and try
        # each candidate in order — the first one that parses as valid JSON wins.
        # This handles multi-fence output (e.g. thinking block + JSON block).
        stripped = raw_content.strip()
        if stripped.startswith("```"):
            candidates = re.findall(
                r"```(?:json)?\s*\n?(.*?)\n?```",
                stripped,
                re.DOTALL,
            )
            if candidates:
                for candidate in candidates:
                    try:
                        scores: dict[str, Any] = json.loads(candidate.strip())
                        return self._validate_scores(scores, raw_content)
                    except (json.JSONDecodeError, JudgeParseError):
                        continue
                raise JudgeParseError("No valid JSON found in any fenced block")
            else:
                # Fallback: strip the opening fence line only
                lines = stripped.split("\n")
                stripped = "\n".join(lines[1:]).strip()
                # Parse inner JSON (non-fenced fallback path)
                try:
                    scores = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise JudgeParseError(
                        f"Judge response content is not valid JSON: {exc} "
                        f"(content: {stripped[:200]!r})"
                    ) from exc
                return self._validate_scores(scores, raw_content)

        # Parse inner JSON (no fence present)
        try:
            scores = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise JudgeParseError(
                f"Judge response content is not valid JSON: {exc} "
                f"(content: {stripped[:200]!r})"
            ) from exc

        # Validate and extract fields
        return self._validate_scores(scores, raw_content)

    def _validate_scores(
        self,
        scores: dict[str, Any],
        raw_content: str,
    ) -> JudgeResponse:
        """Validate that parsed scores are within expected ranges.

        SEC-F6: Reject out-of-range scores rather than clamping silently.

        Raises:
            JudgeParseError: If any required field is missing or out of range.
        """
        required_float_fields = ["accuracy", "consistency", "task_success"]
        for field_name in required_float_fields:
            if field_name not in scores:
                raise JudgeParseError(
                    f"Judge response missing required field: '{field_name}'"
                )
            val = scores[field_name]
            try:
                fval = float(val)
            except (TypeError, ValueError) as exc:
                raise JudgeParseError(
                    f"Judge field '{field_name}' must be a float, got {val!r}"
                ) from exc
            if not (0.0 <= fval <= 1.0):
                raise JudgeParseError(
                    f"Judge field '{field_name}' out of range [0.0, 1.0]: {fval}"
                )
            scores[field_name] = fval

        # Validate hallucination_risk
        hall_raw = scores.get("hallucination_risk", "")
        if hall_raw not in _VALID_HALLUCINATION_RISKS:
            raise JudgeParseError(
                f"Judge field 'hallucination_risk' must be one of "
                f"{sorted(_VALID_HALLUCINATION_RISKS)}, got {hall_raw!r}"
            )

        reasoning: str = str(scores.get("reasoning", ""))

        return JudgeResponse(
            raw_content=raw_content,
            accuracy=scores["accuracy"],
            consistency=scores["consistency"],
            task_success=scores["task_success"],
            hallucination_risk=HallucinationRisk(hall_raw),
            reasoning=reasoning,
        )

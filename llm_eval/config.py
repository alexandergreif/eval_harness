"""
Configuration for the llm_eval library.

EvalConfig is the single source of truth for runtime settings.
Load from environment variables with EvalConfig.from_env().

Security hardening applied:
- SEC-F2: blockbrain_base_url MUST start with https://
- SEC-F4: HTTP timeout is configurable; default (60, 120) connect+read
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from llm_eval.exceptions import ConfigurationError

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_THRESHOLD: float = 0.7

DEFAULT_EVAL_CRITERIA: list[str] = [
    "accuracy",
    "consistency",
    "task_success",
    "hallucination_risk",
]


# ---------------------------------------------------------------------------
# EvalConfig
# ---------------------------------------------------------------------------


@dataclass
class EvalConfig:
    """Runtime configuration -- loaded from env vars or passed explicitly.

    All fields have sensible defaults; at minimum ``blockbrain_api_key``,
    ``judge_bot_id``, and ``judge_agent_task_id`` must be non-empty for
    a real (non-mocked) evaluation run.

    Thread safety: EvalConfig is not thread-safe; share between threads at
    your own risk. Prefer passing separate instances.
    """

    # Blockbrain connection
    blockbrain_base_url: str = "https://blocky.theblockbrain.ai"
    blockbrain_api_key: str = ""         # env: BLOCKBRAIN_API_KEY

    # Judge bot/agent IDs (configured in Blockbrain UI)
    judge_bot_id: str = ""               # env: JUDGE_BOT_ID
    judge_agent_task_id: str = ""        # env: JUDGE_AGENT_TASK_ID

    # Eval defaults
    default_threshold: float = DEFAULT_THRESHOLD
    default_eval_criteria: list[str] = field(
        default_factory=lambda: list(DEFAULT_EVAL_CRITERIA)
    )

    # Persistence
    db_path: str = "evals.db"

    # HTTP timeouts — (connect_seconds, read_seconds)
    # Read timeout is generous because judge evaluations may take time.
    http_timeout: tuple[int, int] = field(default_factory=lambda: (60, 120))

    # Cost tracking (extensible; see cost.py for defaults)
    cost_per_1k_prompt: dict[str, float] = field(default_factory=dict)
    cost_per_1k_completion: dict[str, float] = field(default_factory=dict)

    # v0.3 — optimizer shrink-bot (optional; falls back to judge bot if unset)
    shrink_bot_id: str | None = None          # env: BLOCKBRAIN_SHRINK_BOT_ID
    shrink_agent_task_id: str | None = None   # env: BLOCKBRAIN_SHRINK_AGENT_TASK_ID

    def __post_init__(self) -> None:
        """Validate configuration immediately after construction.

        SEC-F2: Enforce HTTPS-only transport.
        """
        self._validate_base_url()

    def _validate_base_url(self) -> None:
        """Raise ConfigurationError if base_url does not use HTTPS."""
        if not self.blockbrain_base_url.startswith("https://"):
            raise ConfigurationError(
                f"blockbrain_base_url must start with 'https://' "
                f"(got: '{self.blockbrain_base_url}'). "
                "HTTP is not allowed — the Bearer token would be sent in cleartext."
            )

    @classmethod
    def from_env(cls) -> "EvalConfig":
        """Build EvalConfig from environment variables.

        Required env vars (raise ConfigurationError if missing/empty):
          - BLOCKBRAIN_API_KEY
          - JUDGE_BOT_ID
          - JUDGE_AGENT_TASK_ID

        Optional env vars (fall back to defaults):
          - BLOCKBRAIN_BASE_URL  (default: https://blocky.theblockbrain.ai)
          - EVAL_DB_PATH         (default: evals.db)
          - HTTP_CONNECT_TIMEOUT (default: 60)
          - HTTP_READ_TIMEOUT    (default: 120)
        """
        api_key = os.environ.get("BLOCKBRAIN_API_KEY", "")
        bot_id = os.environ.get("JUDGE_BOT_ID", "")
        agent_id = os.environ.get("JUDGE_AGENT_TASK_ID", "")

        missing = [
            name
            for name, val in [
                ("BLOCKBRAIN_API_KEY", api_key),
                ("JUDGE_BOT_ID", bot_id),
                ("JUDGE_AGENT_TASK_ID", agent_id),
            ]
            if not val
        ]
        if missing:
            raise ConfigurationError(
                f"Missing required environment variables: {', '.join(missing)}"
            )

        base_url = os.environ.get(
            "BLOCKBRAIN_BASE_URL", "https://blocky.theblockbrain.ai"
        )
        db_path = os.environ.get("EVAL_DB_PATH", "evals.db")

        try:
            connect_timeout = int(os.environ.get("HTTP_CONNECT_TIMEOUT", "60"))
            read_timeout = int(os.environ.get("HTTP_READ_TIMEOUT", "120"))
        except ValueError as exc:
            raise ConfigurationError(
                f"HTTP_CONNECT_TIMEOUT and HTTP_READ_TIMEOUT must be integers: {exc}"
            ) from exc

        return cls(
            blockbrain_base_url=base_url,
            blockbrain_api_key=api_key,
            judge_bot_id=bot_id,
            judge_agent_task_id=agent_id,
            db_path=db_path,
            http_timeout=(connect_timeout, read_timeout),
            shrink_bot_id=os.environ.get("BLOCKBRAIN_SHRINK_BOT_ID") or None,
            shrink_agent_task_id=os.environ.get("BLOCKBRAIN_SHRINK_AGENT_TASK_ID") or None,
        )

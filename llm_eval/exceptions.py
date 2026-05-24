"""
Exception hierarchy for the llm_eval library.

All exceptions inherit from LLMEvalError for easy catch-all handling:
    try:
        result = run_eval(...)
    except LLMEvalError as exc:
        ...
"""
from __future__ import annotations


class LLMEvalError(Exception):
    """Base exception for all llm_eval library errors."""


class BlockbrainAPIError(LLMEvalError):
    """Raised when the Blockbrain API returns a non-200 status or an
    unexpected response shape.

    SEC-F1: The API key is NEVER stored in response_body or message.
    Call-sites must redact the key before constructing this exception.
    Use BlockbrainClient._redact() for sanitization.
    """

    def __init__(
        self,
        status_code: int,
        message: str,
        response_body: str = "",
    ) -> None:
        self.status_code = status_code
        # response_body is stored as-is; the caller (BlockbrainClient) is
        # responsible for redacting the API key before passing it here.
        self.response_body = response_body
        super().__init__(f"[HTTP {status_code}] {message}")

    def __str__(self) -> str:
        base = super().__str__()
        if self.response_body:
            # Truncate to 256 chars to avoid leaking large bodies into logs.
            truncated = self.response_body[:256]
            return f"{base} | body: {truncated}"
        return base


class JudgeParseError(LLMEvalError):
    """Raised when the Judge-Bot response cannot be parsed as valid JSON scores,
    when required keys are missing, or when numeric scores are out of [0.0, 1.0].
    """


class ConfigurationError(LLMEvalError):
    """Raised when required configuration values (api_key, bot_id, base_url,
    etc.) are missing or invalid.
    """


class GoldenModeNotImplementedError(LLMEvalError, NotImplementedError):
    """Raised when golden dataset evaluation mode is requested.

    Kept for backwards compatibility. V0.2 implements golden mode;
    this exception is no longer raised from library code but remains
    importable for callers that catch it explicitly.
    """

    def __init__(self) -> None:
        super().__init__(
            "Golden dataset evaluation mode is not implemented in MVP. "
            "Use EvalMode.JUDGE for the current release."
        )


class DuplicateDatasetNameError(LLMEvalError):
    """Raised when a golden dataset with the given name already exists.

    DBv2-F8: save_golden_dataset() raises this on sqlite3.IntegrityError
    (UNIQUE constraint on golden_datasets.name).
    """

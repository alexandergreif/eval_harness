"""
Session state management and TOML settings I/O for the Eval Workbench UI.

V0.2-SEC-1: Settings TOML lives at XDG_CONFIG_HOME/llm_eval/ui_settings.toml
(~/.config/llm_eval/ fallback). chmod 0o600 enforced on every write.
API key env var (BLOCKBRAIN_API_KEY) takes precedence over TOML.

V0.2-SEC-8: stdlib tomllib (3.11+) for reads, tomli-w for writes.
V0.2-SEC-2: Warn if streamlit is not bound to localhost.
"""
from __future__ import annotations

import os
import stat
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import streamlit as st  # noqa: F401  # type-only


# ---------------------------------------------------------------------------
# XDG config path helpers
# ---------------------------------------------------------------------------


def _config_dir() -> Path:
    """Return XDG_CONFIG_HOME/llm_eval or ~/.config/llm_eval."""
    xdg = os.environ.get("XDG_CONFIG_HOME", "")
    if xdg:
        return Path(xdg) / "llm_eval"
    return Path.home() / ".config" / "llm_eval"


def _settings_path() -> Path:
    """Return full path to ui_settings.toml."""
    return _config_dir() / "ui_settings.toml"


# ---------------------------------------------------------------------------
# UISettings dataclass
# ---------------------------------------------------------------------------


@dataclass
class UISettings:
    """Settings persisted to TOML. Merged with env vars by build_eval_config()."""
    base_url: str = "https://blocky.theblockbrain.ai"
    api_key: str = ""           # Plaintext; env var BLOCKBRAIN_API_KEY takes precedence
    judge_bot_id: str = ""
    judge_agent_task_id: str = ""
    default_threshold: float = 0.7
    db_path: str = "evals.db"
    theme: str = "default"      # Reserved for future use


# ---------------------------------------------------------------------------
# TOML I/O
# ---------------------------------------------------------------------------


_SETTINGS_HEADER = """\
# WARNING: api_key is stored in plaintext.
# For production use, set BLOCKBRAIN_API_KEY as an environment variable instead.
# This file is chmod 0o600 (owner read/write only).

"""


def load_settings() -> UISettings:
    """Read settings from TOML file. Returns defaults if file does not exist.

    V0.2-SEC-1: Uses stdlib tomllib (Python 3.11+) for reading.
    """
    path = _settings_path()
    if not path.exists():
        return UISettings()
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
        bb = data.get("blockbrain", {})
        ev = data.get("eval", {})
        ui = data.get("ui", {})
        return UISettings(
            base_url=bb.get("base_url", "https://blocky.theblockbrain.ai"),
            api_key=bb.get("api_key", ""),
            judge_bot_id=bb.get("judge_bot_id", ""),
            judge_agent_task_id=bb.get("judge_agent_task_id", ""),
            default_threshold=float(ev.get("default_threshold", 0.7)),
            db_path=ev.get("db_path", "evals.db"),
            theme=ui.get("theme", "default"),
        )
    except Exception:
        return UISettings()


def save_settings(settings: UISettings) -> None:
    """Write settings to TOML file with chmod 0o600.

    V0.2-SEC-1: chmod enforced on EVERY write, not just creation.
    V0.2-SEC-8: Uses tomli-w for writing.
    V0.2-SEC-7: Caller must validate base_url starts with https:// BEFORE calling.
    """
    import tomli_w  # type: ignore[import-untyped]

    config_dir = _config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)

    # chmod 0o700 on directory (V0.2-SEC-1)
    try:
        os.chmod(config_dir, 0o700)
    except OSError:
        pass

    path = _settings_path()
    data = {
        "blockbrain": {
            "base_url": settings.base_url,
            "api_key": settings.api_key,
            "judge_bot_id": settings.judge_bot_id,
            "judge_agent_task_id": settings.judge_agent_task_id,
        },
        "eval": {
            "default_threshold": settings.default_threshold,
            "db_path": settings.db_path,
        },
        "ui": {
            "theme": settings.theme,
        },
    }

    # Write header comment + TOML content
    toml_bytes = tomli_w.dumps(data).encode("utf-8")
    with open(path, "wb") as f:
        f.write(_SETTINGS_HEADER.encode("utf-8"))
        f.write(toml_bytes)

    # V0.2-SEC-1: chmod 0o600 on EVERY write
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def effective_api_key(settings: UISettings) -> str:
    """Return effective API key: env var > TOML > empty.

    V0.2-SEC-1: BLOCKBRAIN_API_KEY env var always wins.
    """
    return os.environ.get("BLOCKBRAIN_API_KEY") or settings.api_key


def effective_base_url(settings: UISettings) -> str:
    """Return effective base URL: env var > TOML > default."""
    return os.environ.get("BLOCKBRAIN_BASE_URL") or settings.base_url


# ---------------------------------------------------------------------------
# build_eval_config
# ---------------------------------------------------------------------------


def build_eval_config(settings: UISettings | None = None) -> "EvalConfig":  # type: ignore[name-defined]
    """Build an EvalConfig from UISettings + env var overrides.

    V0.2-SEC-1 precedence: env > TOML > default.

    v0.3 additions: shrink_bot_id and shrink_agent_task_id from env vars
    BLOCKBRAIN_SHRINK_BOT_ID / BLOCKBRAIN_SHRINK_AGENT_TASK_ID.

    Args:
        settings: UISettings to use. If None (default), calls load_settings()
            to read the TOML config file. Pass an explicit UISettings in tests
            to avoid touching the filesystem.
    """
    if settings is None:
        settings = load_settings()
    from llm_eval.config import EvalConfig
    return EvalConfig(
        blockbrain_base_url=effective_base_url(settings),
        blockbrain_api_key=effective_api_key(settings),
        judge_bot_id=os.environ.get("JUDGE_BOT_ID") or settings.judge_bot_id,
        judge_agent_task_id=os.environ.get("JUDGE_AGENT_TASK_ID") or settings.judge_agent_task_id,
        default_threshold=settings.default_threshold,
        db_path=settings.db_path,
        # v0.3 — optimizer shrink-bot (env > None)
        shrink_bot_id=os.environ.get("BLOCKBRAIN_SHRINK_BOT_ID") or None,
        shrink_agent_task_id=os.environ.get("BLOCKBRAIN_SHRINK_AGENT_TASK_ID") or None,
    )


# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------


def init_session_state() -> None:
    """Initialize Streamlit session state with settings from TOML.

    UX-must-have-11: Called once per session from every page top.
    V0.2-SEC-2: Warn if streamlit is not bound to localhost.
    """
    import streamlit as st

    if "settings" not in st.session_state:
        st.session_state["settings"] = load_settings()

    if "current_eval_result" not in st.session_state:
        st.session_state["current_eval_result"] = None

    if "connection_status" not in st.session_state:
        st.session_state["connection_status"] = "untested"

    if "redact_history" not in st.session_state:
        st.session_state["redact_history"] = False

    # V0.2-SEC-2: Check server binding
    try:
        import streamlit.config as _stcfg
        server_addr = _stcfg.get_option("server.address")
        if server_addr not in ("localhost", "127.0.0.1"):
            st.warning(
                f"Security warning: Streamlit is bound to '{server_addr}' instead of "
                "'localhost'. The Eval Workbench is designed for single-user localhost "
                "use only. Binding to other interfaces exposes your API key and eval "
                "data to the network. Run with: "
                "`streamlit run llm_eval_ui/app.py --server.address localhost`"
            )
    except Exception:
        pass

"""
Tests for llm_eval_ui/state.py — TOML settings I/O and build_eval_config.

P10.1: load/save TOML round-trip, env-var precedence, build_eval_config correctness.

Note: These tests import from llm_eval_ui, which requires streamlit to be installed.
They are skipped if streamlit is not available.
"""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

# Skip if streamlit/tomli-w not installed (UI extras not installed)
streamlit_available = True
try:
    import streamlit  # noqa: F401
    import tomli_w   # noqa: F401
except ImportError:
    streamlit_available = False


pytestmark = pytest.mark.skipif(
    not streamlit_available,
    reason="streamlit and tomli-w not installed (run: pip install -e '.[ui]')",
)


@pytest.fixture
def tmp_config_dir(tmp_path: Path) -> Path:
    """Temporary XDG_CONFIG_HOME directory."""
    return tmp_path


@pytest.fixture
def settings_path(tmp_config_dir: Path) -> Path:
    """Override XDG_CONFIG_HOME to use temp directory."""
    return tmp_config_dir / "llm_eval" / "ui_settings.toml"


class TestLoadSaveRoundTrip:
    def test_save_and_load_roundtrip(self, tmp_config_dir: Path) -> None:
        """TOML save → load round-trip preserves all settings."""
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_config_dir)}, clear=False):
            from llm_eval_ui.state import UISettings, load_settings, save_settings

            original = UISettings(
                base_url="https://example.com",
                api_key="test-key",
                judge_bot_id="bot-1",
                judge_agent_task_id="task-1",
                default_threshold=0.8,
                db_path="test.db",
            )
            save_settings(original)
            loaded = load_settings()

        assert loaded.base_url == "https://example.com"
        assert loaded.api_key == "test-key"
        assert loaded.judge_bot_id == "bot-1"
        assert loaded.judge_agent_task_id == "task-1"
        assert loaded.default_threshold == pytest.approx(0.8)
        assert loaded.db_path == "test.db"

    def test_load_returns_defaults_when_no_file(self, tmp_config_dir: Path) -> None:
        """load_settings() returns defaults when TOML file does not exist."""
        non_existent = tmp_config_dir / "nonexistent"
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(non_existent)}, clear=False):
            from llm_eval_ui.state import UISettings, load_settings

            settings = load_settings()

        assert settings.base_url == "https://blocky.theblockbrain.ai"
        assert settings.api_key == ""
        assert settings.default_threshold == pytest.approx(0.7)

    def test_save_sets_file_permissions_0600(self, tmp_config_dir: Path) -> None:
        """V0.2-SEC-1: chmod 0o600 enforced on every write."""
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_config_dir)}, clear=False):
            from llm_eval_ui.state import UISettings, save_settings, _settings_path

            save_settings(UISettings())
            path = _settings_path()

        file_mode = stat.S_IMODE(os.stat(path).st_mode)
        assert file_mode == 0o600, f"Expected 0o600, got {oct(file_mode)}"

    def test_save_twice_still_0600(self, tmp_config_dir: Path) -> None:
        """V0.2-SEC-1: chmod 0o600 applied on EVERY write, not just creation."""
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_config_dir)}, clear=False):
            from llm_eval_ui.state import UISettings, save_settings, _settings_path

            s = UISettings()
            save_settings(s)
            # Manually change permissions
            path = _settings_path()
            os.chmod(path, 0o644)
            # Save again — must restore 0o600
            save_settings(s)

        file_mode = stat.S_IMODE(os.stat(path).st_mode)
        assert file_mode == 0o600, f"Expected 0o600 after re-save, got {oct(file_mode)}"


class TestEnvVarPrecedence:
    def test_env_api_key_overrides_toml(self, tmp_config_dir: Path) -> None:
        """V0.2-SEC-1: BLOCKBRAIN_API_KEY env var wins over TOML."""
        with patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": str(tmp_config_dir), "BLOCKBRAIN_API_KEY": "env-key"},
            clear=False,
        ):
            from llm_eval_ui.state import UISettings, effective_api_key

            settings = UISettings(api_key="toml-key")
            result = effective_api_key(settings)

        assert result == "env-key"

    def test_toml_api_key_used_when_no_env(self, tmp_config_dir: Path) -> None:
        """TOML api_key is used when BLOCKBRAIN_API_KEY env is not set."""
        env_without_key = {k: v for k, v in os.environ.items() if k != "BLOCKBRAIN_API_KEY"}
        env_without_key["XDG_CONFIG_HOME"] = str(tmp_config_dir)

        with patch.dict(os.environ, env_without_key, clear=True):
            from llm_eval_ui.state import UISettings, effective_api_key

            settings = UISettings(api_key="toml-key")
            result = effective_api_key(settings)

        assert result == "toml-key"

    def test_env_base_url_overrides_toml(self, tmp_config_dir: Path) -> None:
        """BLOCKBRAIN_BASE_URL env var wins over TOML."""
        with patch.dict(
            os.environ,
            {
                "XDG_CONFIG_HOME": str(tmp_config_dir),
                "BLOCKBRAIN_BASE_URL": "https://env-url.example.com",
            },
            clear=False,
        ):
            from llm_eval_ui.state import UISettings, effective_base_url

            settings = UISettings(base_url="https://toml-url.example.com")
            result = effective_base_url(settings)

        assert result == "https://env-url.example.com"


class TestBuildEvalConfig:
    def test_build_eval_config_uses_settings(self, tmp_config_dir: Path) -> None:
        """build_eval_config() uses UISettings fields."""
        env_no_overrides = {k: v for k, v in os.environ.items()
                            if k not in ("BLOCKBRAIN_API_KEY", "BLOCKBRAIN_BASE_URL",
                                         "JUDGE_BOT_ID", "JUDGE_AGENT_TASK_ID",
                                         "BLOCKBRAIN_SHRINK_BOT_ID", "BLOCKBRAIN_SHRINK_AGENT_TASK_ID")}
        env_no_overrides["XDG_CONFIG_HOME"] = str(tmp_config_dir)

        with patch.dict(os.environ, env_no_overrides, clear=True):
            from llm_eval_ui.state import UISettings, build_eval_config

            settings = UISettings(
                base_url="https://example.com",
                api_key="my-key",
                judge_bot_id="bot-1",
                judge_agent_task_id="task-1",
                default_threshold=0.6,
                db_path="test.db",
            )
            cfg = build_eval_config(settings)

        assert cfg.blockbrain_base_url == "https://example.com"
        assert cfg.blockbrain_api_key == "my-key"
        assert cfg.judge_bot_id == "bot-1"
        assert cfg.judge_agent_task_id == "task-1"
        assert cfg.default_threshold == pytest.approx(0.6)
        assert cfg.db_path == "test.db"


class TestBuildEvalConfigV03Fields:
    """SECONDARY-FIX 6: build_eval_config v0.3 shrink-bot env var coverage."""

    def test_shrink_bot_id_from_env(self, tmp_config_dir: Path) -> None:
        """BLOCKBRAIN_SHRINK_BOT_ID env var → config.shrink_bot_id set."""
        env = {
            "XDG_CONFIG_HOME": str(tmp_config_dir),
            "BLOCKBRAIN_SHRINK_BOT_ID": "shrink-bot-123",
        }
        with patch.dict(os.environ, env, clear=False):
            from llm_eval_ui.state import UISettings, build_eval_config
            cfg = build_eval_config(UISettings(base_url="https://example.com"))

        assert cfg.shrink_bot_id == "shrink-bot-123"

    def test_shrink_agent_task_id_from_env(self, tmp_config_dir: Path) -> None:
        """BLOCKBRAIN_SHRINK_AGENT_TASK_ID env var → config.shrink_agent_task_id set."""
        env = {
            "XDG_CONFIG_HOME": str(tmp_config_dir),
            "BLOCKBRAIN_SHRINK_AGENT_TASK_ID": "shrink-task-456",
        }
        with patch.dict(os.environ, env, clear=False):
            from llm_eval_ui.state import UISettings, build_eval_config
            cfg = build_eval_config(UISettings(base_url="https://example.com"))

        assert cfg.shrink_agent_task_id == "shrink-task-456"

    def test_shrink_fields_fall_back_to_none_when_env_unset(self, tmp_config_dir: Path) -> None:
        """shrink_bot_id and shrink_agent_task_id default to None when env vars are unset."""
        env_without_shrink = {
            k: v for k, v in os.environ.items()
            if k not in ("BLOCKBRAIN_SHRINK_BOT_ID", "BLOCKBRAIN_SHRINK_AGENT_TASK_ID")
        }
        env_without_shrink["XDG_CONFIG_HOME"] = str(tmp_config_dir)

        with patch.dict(os.environ, env_without_shrink, clear=True):
            from llm_eval_ui.state import UISettings, build_eval_config
            cfg = build_eval_config(UISettings(base_url="https://example.com"))

        assert cfg.shrink_bot_id is None
        assert cfg.shrink_agent_task_id is None

    def test_build_eval_config_no_args_uses_load_settings(self, tmp_config_dir: Path) -> None:
        """build_eval_config() with no args falls back to load_settings() (TOML or defaults)."""
        env = {"XDG_CONFIG_HOME": str(tmp_config_dir)}
        with patch.dict(os.environ, env, clear=False):
            from llm_eval_ui.state import build_eval_config
            # Should not raise even with no TOML file present — defaults are used.
            cfg = build_eval_config()

        # Defaults come from UISettings defaults
        assert cfg.blockbrain_base_url == "https://blocky.theblockbrain.ai"
        assert cfg.db_path == "evals.db"


# ---------------------------------------------------------------------------
# V0.2-F4 — get_dao is defined only in dao_cache.py (module-level singleton)
# ---------------------------------------------------------------------------


class TestGetDaoModuleLevelSingleton:
    """V0.2-F4: The canonical get_dao is defined in dao_cache.py only.

    All page files must import from llm_eval_ui.dao_cache, NOT define their own
    local @st.cache_resource get_dao. This test verifies by static inspection
    that no page file contains 'def get_dao'.
    """

    def test_get_dao_not_defined_in_page_files(self) -> None:
        """Static check: no page .py file defines its own get_dao function."""
        import pathlib

        pages_dir = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages"
        )
        page_files = [p for p in pages_dir.glob("*.py") if p.name != "__init__.py"]

        pages_with_local_get_dao = []
        for page_file in page_files:
            source = page_file.read_text(encoding="utf-8")
            if "def get_dao(" in source:
                pages_with_local_get_dao.append(page_file.name)

        assert not pages_with_local_get_dao, (
            f"The following pages define their own get_dao — they should import from "
            f"llm_eval_ui.dao_cache instead: {pages_with_local_get_dao}"
        )

    def test_get_dao_importable_from_dao_cache(self) -> None:
        """get_dao is importable from llm_eval_ui.dao_cache and is callable."""
        from llm_eval_ui.dao_cache import get_dao
        assert callable(get_dao)

    def test_dao_cache_is_only_definition(self) -> None:
        """dao_cache.py is the sole file that defines get_dao (grep-level singleton check)."""
        import pathlib
        import inspect
        from llm_eval_ui.dao_cache import get_dao

        # The function's source file must be dao_cache.py
        source_file = inspect.getfile(get_dao.__wrapped__ if hasattr(get_dao, "__wrapped__") else get_dao)
        assert "dao_cache" in pathlib.Path(source_file).name, (
            f"get_dao's source file is {source_file!r}, expected dao_cache.py"
        )

"""
Configuration page — Connection + Judge Bot settings.

UX-must-have-1: Merged Settings + Bots into a single Configuration page.
V0.2-SEC-1: API key env var override shown with disabled field.
V0.2-SEC-7: Save validates base_url starts with https:// before writing.
V0.2-SEC-2: fetch_active_bot_details used for agent task dropdown.
"""
from __future__ import annotations

import os

import streamlit as st

from llm_eval_ui.state import (
    UISettings,
    build_eval_config,
    effective_api_key,
    init_session_state,
    load_settings,
    save_settings,
)
from llm_eval_ui.widgets import error_panel

if "settings" not in st.session_state:
    init_session_state()

st.title("Configuration")
st.markdown("Configure your Blockbrain connection and Judge Bot settings.")

settings: UISettings = st.session_state["settings"]

# ---------------------------------------------------------------------------
# Section: Connection
# ---------------------------------------------------------------------------

st.header("Connection")

env_api_key = os.environ.get("BLOCKBRAIN_API_KEY", "")
env_base_url = os.environ.get("BLOCKBRAIN_BASE_URL", "")

# Base URL
if env_base_url:
    st.text_input(
        "Blockbrain Base URL",
        value=env_base_url,
        disabled=True,
        help="Overridden by BLOCKBRAIN_BASE_URL environment variable.",
    )
    st.caption("Base URL loaded from environment variable BLOCKBRAIN_BASE_URL.")
else:
    new_base_url = st.text_input(
        "Blockbrain Base URL",
        value=settings.base_url,
        help="Must start with https://",
    )

# API Key
if env_api_key:
    st.text_input(
        "API Key",
        value="",
        placeholder="from env (BLOCKBRAIN_API_KEY)",
        type="password",
        disabled=True,
        help="Overridden by BLOCKBRAIN_API_KEY environment variable.",
    )
    st.caption("API key loaded from environment variable BLOCKBRAIN_API_KEY.")
else:
    new_api_key = st.text_input(
        "API Key",
        value=settings.api_key,
        type="password",
        help="Stored in plaintext at ~/.config/llm_eval/ui_settings.toml (chmod 0o600).",
    )

# ---------------------------------------------------------------------------
# Section: Judge Bot
# ---------------------------------------------------------------------------

st.header("Judge Bot")

new_bot_id = st.text_input(
    "Judge Bot ID",
    value=settings.judge_bot_id,
    help="The Blockbrain bot ID used for LLM-as-Judge evaluation.",
)

# Fetch agent tasks if bot ID is set
agent_task_options: list[tuple[str, str]] = []  # (name, _id)
if new_bot_id.strip():
    if st.button("Fetch Agent Tasks"):
        try:
            cfg = build_eval_config(settings)
            from llm_eval.blockbrain_client import BlockbrainClient
            client = BlockbrainClient(cfg)
            bot_details = client.fetch_active_bot_details(new_bot_id.strip())
            categories = bot_details.get("agentTaskCategories", [])
            for cat in categories:
                for task in cat.get("agentTasks", []):
                    if task.get("isActive", True):
                        agent_task_options.append((task.get("name", ""), task.get("_id", "")))
            if agent_task_options:
                st.session_state["agent_task_options"] = agent_task_options
                st.success(f"Loaded {len(agent_task_options)} agent tasks.")
            else:
                st.info("No active agent tasks found for this bot.")
        except Exception as e:
            error_panel(e)

# Agent Task ID — dropdown or manual
cached_options = st.session_state.get("agent_task_options", [])
if cached_options:
    task_names = [f"{name} ({tid})" for name, tid in cached_options]
    task_ids = [tid for _, tid in cached_options]
    selected_idx = 0
    if settings.judge_agent_task_id in task_ids:
        selected_idx = task_ids.index(settings.judge_agent_task_id)
    choice = st.selectbox(
        "Judge Agent Task",
        options=task_names,
        index=selected_idx,
        help="Select the agent task to use as the judge.",
    )
    new_agent_task_id = task_ids[task_names.index(choice)]
else:
    new_agent_task_id = st.text_input(
        "Judge Agent Task ID",
        value=settings.judge_agent_task_id,
        help="Enter the agent task ID manually, or click 'Fetch Agent Tasks' above.",
    )

# ---------------------------------------------------------------------------
# Section: Eval Defaults
# ---------------------------------------------------------------------------

st.header("Eval Defaults")

new_threshold = st.slider(
    "Default Pass Threshold",
    min_value=0.0,
    max_value=1.0,
    value=float(settings.default_threshold),
    step=0.05,
    help="Score >= threshold → PASSED.",
)

new_db_path = st.text_input(
    "Database Path",
    value=settings.db_path,
    help="Path to the SQLite evaluation database.",
)

# ---------------------------------------------------------------------------
# Save button
# ---------------------------------------------------------------------------

if st.button("Save Settings", type="primary"):
    # V0.2-SEC-7: Validate base_url BEFORE writing
    final_base_url = env_base_url or (new_base_url if not env_base_url else env_base_url)
    if not final_base_url.startswith("https://"):
        st.error(
            "Base URL must start with 'https://'. "
            "Plaintext HTTP would transmit your API key in cleartext. "
            "Settings NOT saved."
        )
    else:
        updated = UISettings(
            base_url=final_base_url,
            api_key=env_api_key or (new_api_key if not env_api_key else ""),
            judge_bot_id=new_bot_id.strip(),
            judge_agent_task_id=new_agent_task_id.strip(),
            default_threshold=new_threshold,
            db_path=new_db_path.strip() or "evals.db",
        )
        try:
            # V0.2-SEC-7: Validate via EvalConfig.__post_init__
            from llm_eval.config import EvalConfig
            EvalConfig(
                blockbrain_base_url=updated.base_url,
                blockbrain_api_key=updated.api_key or "placeholder",
                judge_bot_id=updated.judge_bot_id or "placeholder",
                judge_agent_task_id=updated.judge_agent_task_id or "placeholder",
            )
        except Exception as e:
            st.error(f"Invalid settings: {e}")
        else:
            save_settings(updated)
            st.session_state["settings"] = updated
            # V0.2-F4: Invalidate cached EvalDAO so the new db_path takes effect immediately
            from llm_eval_ui.dao_cache import get_dao
            get_dao.clear()
            # V0.2-SEC-1: One-line caption after save
            st.caption(
                "Settings saved (mode 0600). Plaintext API key — prefer setting "
                "BLOCKBRAIN_API_KEY env var for hardening."
            )
            st.success("Settings saved successfully.")

# ---------------------------------------------------------------------------
# Test Connection
# ---------------------------------------------------------------------------

st.markdown("---")
st.subheader("Test Connection")

if st.button("Test Connection"):
    try:
        cfg = build_eval_config(st.session_state["settings"])
        from llm_eval.blockbrain_client import BlockbrainClient
        client = BlockbrainClient(cfg)
        # Fetch bot details as a lightweight connectivity check
        bot_details = client.fetch_active_bot_details(cfg.judge_bot_id)
        bot_name = bot_details.get("name", "unknown")
        st.success(f"Connected! Bot: {bot_name}")
        st.session_state["connection_status"] = "connected"
    except Exception as e:
        error_panel(e)
        st.session_state["connection_status"] = "disconnected"

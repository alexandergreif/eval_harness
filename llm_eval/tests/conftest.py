"""
Shared pytest fixtures for llm_eval test suite.
"""
from __future__ import annotations

import pytest

from llm_eval.config import EvalConfig
from llm_eval.types import EvalInput, EvalMode


@pytest.fixture
def minimal_config() -> EvalConfig:
    """A minimal EvalConfig with fake credentials for testing."""
    return EvalConfig(
        blockbrain_base_url="https://blocky.theblockbrain.ai",
        blockbrain_api_key="test-api-key-abc123",
        judge_bot_id="bot-test-id",
        judge_agent_task_id="agent-test-id",
        db_path=":memory:",
    )


@pytest.fixture
def sample_eval_input() -> EvalInput:
    """A simple EvalInput for judge mode."""
    return EvalInput(
        prompt="What is the capital of France?",
        output="The capital of France is Paris.",
        model="gpt-4o",
        mode=EvalMode.JUDGE,
    )

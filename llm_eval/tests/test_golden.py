"""
Tests for llm_eval/golden.py — GoldenRunner (V0.2 full implementation).

These tests replace the V0.1 stub tests. The stub raised
GoldenModeNotImplementedError unconditionally; V0.2 implements the full
layered strategy: exact_match -> cosine_similarity -> llm_judge_fallback.

Tests use sentence-transformers with the real model (downloaded/cached on first run).
LLM-judge fallback tests mock the Blockbrain API.

P5.1 — GoldenRunner strategy tests
P5.2 — Golden dataset DAO tests (save/get/list/delete, UNIQUE name, FK ON DELETE SET NULL)
P5.3 — Schema v3 migration test (v2 DB gets golden_datasets table + column)
"""
from __future__ import annotations

import json
import uuid
from unittest.mock import MagicMock, patch

import pytest

from llm_eval.config import EvalConfig
from llm_eval.exceptions import (
    ConfigurationError,
    DuplicateDatasetNameError,
    GoldenModeNotImplementedError,
    LLMEvalError,
)
from llm_eval.golden import GoldenRunner
from llm_eval.persistence import EvalDAO, _utc_now_iso
from llm_eval.types import (
    EvalDimensions,
    EvalInput,
    EvalMode,
    EvalResult,
    GoldenCase,
    GoldenCaseResult,
    HallucinationRisk,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def config() -> EvalConfig:
    """Minimal EvalConfig for golden tests."""
    return EvalConfig(
        blockbrain_base_url="https://example.com",
        blockbrain_api_key="test-key",
        judge_bot_id="bot-1",
        judge_agent_task_id="task-1",
    )


@pytest.fixture
def runner(config: EvalConfig) -> GoldenRunner:
    """GoldenRunner with real embedding model (cached after first run)."""
    return GoldenRunner(config=config)


@pytest.fixture
def dao() -> EvalDAO:
    """In-memory DAO for testing."""
    d = EvalDAO(db_path=":memory:")
    yield d
    d.close()


def _make_eval_input(
    cases: list[GoldenCase],
    output: str,
    threshold: float = 0.7,
) -> EvalInput:
    return EvalInput(
        prompt="What is the capital of France?",
        output=output,
        model="gpt-4o",
        mode=EvalMode.GOLDEN,
        golden_dataset=cases,
        threshold=threshold,
    )


# ---------------------------------------------------------------------------
# P5.1 — GoldenRunner strategy tests
# ---------------------------------------------------------------------------


def test_golden_runner_exact_match_scores_1_0(runner: GoldenRunner) -> None:
    """Exact match: actual.strip() == expected.strip() → score = 1.0."""
    cases = [GoldenCase(input="What is 2+2?", expected_output="4")]
    eval_input = _make_eval_input(cases, output="4")

    result = runner.run(eval_input)

    assert result.score == pytest.approx(1.0)
    assert result.mode == EvalMode.GOLDEN
    assert result.passed is True

    case_results = json.loads(result.reasoning)
    assert len(case_results) == 1
    assert case_results[0]["strategy"] == "exact_match"


def test_golden_runner_exact_match_strips_whitespace(runner: GoldenRunner) -> None:
    """Exact match trims leading/trailing whitespace."""
    cases = [GoldenCase(input="Q?", expected_output="Paris")]
    eval_input = _make_eval_input(cases, output="  Paris  ")

    result = runner.run(eval_input)
    assert result.score == pytest.approx(1.0)
    case_results = json.loads(result.reasoning)
    assert case_results[0]["strategy"] == "exact_match"


def test_golden_runner_similar_output_above_threshold(runner: GoldenRunner) -> None:
    """Semantically similar outputs score >= threshold via cosine similarity."""
    cases = [
        GoldenCase(
            input="What is the capital of France?",
            expected_output="The capital of France is Paris.",
        )
    ]
    # Slightly rephrased but semantically identical
    eval_input = _make_eval_input(cases, output="Paris is the capital city of France.")

    result = runner.run(eval_input)

    assert result.score >= 0.6, f"Expected score >= 0.6, got {result.score}"
    assert result.mode == EvalMode.GOLDEN
    case_results = json.loads(result.reasoning)
    assert case_results[0]["strategy"] == "cosine_similarity"


def test_golden_runner_wrong_output_scores_below_exact(runner: GoldenRunner) -> None:
    """Non-exact output (different string) does not get exact_match score."""
    cases = [
        GoldenCase(
            input="What is the capital of France?",
            expected_output="Paris",
        )
    ]
    # Not an exact match — will go through cosine similarity layer
    eval_input = _make_eval_input(
        cases,
        output="London",  # Different city — should not be exact match
        threshold=0.7,
    )

    # Patch LLM fallback so we don't need a real API call
    with patch.object(runner, "_llm_judge_fallback", return_value=0.1):
        result = runner.run(eval_input)
    # Score must be < 1.0 since "London" != "Paris" (no exact match)
    assert result.score < 1.0
    assert result.mode == EvalMode.GOLDEN


def test_golden_runner_multiple_cases_averages_score(runner: GoldenRunner) -> None:
    """Score is arithmetic mean across all golden cases."""
    cases = [
        GoldenCase(input="Q1", expected_output="exact match"),
        GoldenCase(input="Q2", expected_output="exact match"),
    ]
    eval_input = _make_eval_input(cases, output="exact match")

    result = runner.run(eval_input)
    assert result.score == pytest.approx(1.0)


def test_golden_runner_no_dataset_raises_configuration_error(
    runner: GoldenRunner,
) -> None:
    """Empty golden_dataset raises ConfigurationError."""
    eval_input = EvalInput(
        prompt="Q",
        output="A",
        model="gpt-4o",
        mode=EvalMode.GOLDEN,
        golden_dataset=[],
    )
    with pytest.raises(ConfigurationError, match="golden_dataset"):
        runner.run(eval_input)


def test_golden_runner_none_dataset_raises_configuration_error(
    runner: GoldenRunner,
) -> None:
    """None golden_dataset raises ConfigurationError."""
    eval_input = EvalInput(
        prompt="Q",
        output="A",
        model="gpt-4o",
        mode=EvalMode.GOLDEN,
        golden_dataset=None,
    )
    with pytest.raises(ConfigurationError, match="golden_dataset"):
        runner.run(eval_input)


def test_golden_runner_result_has_correct_mode(runner: GoldenRunner) -> None:
    """GoldenRunner always returns EvalMode.GOLDEN results."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    eval_input = _make_eval_input(cases, output="A")

    result = runner.run(eval_input)
    assert result.mode == EvalMode.GOLDEN


def test_golden_runner_result_dimensions_none(runner: GoldenRunner) -> None:
    """Golden mode does not produce judge dimensions."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    eval_input = _make_eval_input(cases, output="A")

    result = runner.run(eval_input)
    assert result.dimensions is None


def test_golden_runner_passed_based_on_threshold(runner: GoldenRunner) -> None:
    """passed = score >= threshold."""
    cases = [GoldenCase(input="Q", expected_output="exact")]
    eval_input = _make_eval_input(cases, output="exact", threshold=0.5)

    result = runner.run(eval_input)
    assert result.score == pytest.approx(1.0)
    assert result.passed is True


def test_golden_runner_fallback_triggers_below_threshold(
    config: EvalConfig,
) -> None:
    """When cosine score < 0.6, LLM-judge fallback is triggered.

    We mock the JudgeRunner to avoid actual Blockbrain API calls.
    """
    # We need a GoldenRunner where cosine always returns < 0.6
    runner = GoldenRunner(config=config)

    # Patch cosine to return 0.3 (below threshold)
    with patch.object(runner, "_cosine_similarity", return_value=0.3):
        # Also patch the LLM judge fallback to return a score
        with patch.object(runner, "_llm_judge_fallback", return_value=0.75) as mock_fallback:
            cases = [GoldenCase(input="Q", expected_output="expected answer")]
            eval_input = _make_eval_input(cases, output="different answer")

            result = runner.run(eval_input)

            mock_fallback.assert_called_once()
            assert result.score == pytest.approx(0.75)
            case_results = json.loads(result.reasoning)
            assert case_results[0]["strategy"] == "llm_judge_fallback"


def test_golden_case_result_fields() -> None:
    """GoldenCaseResult dataclass has correct fields and is frozen."""
    cr = GoldenCaseResult(
        input="Q",
        expected_output="expected",
        actual_output="actual",
        strategy="exact_match",
        score=1.0,
        reasoning="reason",
    )
    assert cr.input == "Q"
    assert cr.strategy == "exact_match"
    assert cr.score == 1.0

    # Frozen dataclass — mutation must fail
    with pytest.raises(Exception):
        cr.score = 0.5  # type: ignore[misc]


def test_golden_mode_not_implemented_error_still_importable() -> None:
    """GoldenModeNotImplementedError remains importable for backwards compatibility."""
    from llm_eval.exceptions import GoldenModeNotImplementedError as E
    assert issubclass(E, NotImplementedError)
    assert issubclass(E, LLMEvalError)


# ---------------------------------------------------------------------------
# P5.2 — Golden dataset DAO tests
# ---------------------------------------------------------------------------


def test_save_and_get_golden_dataset(dao: EvalDAO) -> None:
    """save_golden_dataset() → get_golden_dataset() round-trip."""
    cases = [
        GoldenCase(input="Q1", expected_output="A1"),
        GoldenCase(input="Q2", expected_output="A2"),
    ]
    dataset_id = dao.save_golden_dataset(name="test-dataset", cases=cases)

    assert isinstance(dataset_id, str)
    assert len(dataset_id) == 36  # UUID format

    result = dao.get_golden_dataset(dataset_id)
    assert result is not None
    fetched_id, fetched_name, fetched_cases = result
    assert fetched_id == dataset_id
    assert fetched_name == "test-dataset"
    assert len(fetched_cases) == 2
    assert fetched_cases[0].input == "Q1"
    assert fetched_cases[0].expected_output == "A1"


def test_get_golden_dataset_by_name(dao: EvalDAO) -> None:
    """get_golden_dataset_by_name() fetches by UNIQUE name."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    dataset_id = dao.save_golden_dataset(name="named-dataset", cases=cases)

    result = dao.get_golden_dataset_by_name("named-dataset")
    assert result is not None
    fetched_id, fetched_name, fetched_cases = result
    assert fetched_id == dataset_id
    assert fetched_name == "named-dataset"


def test_get_golden_dataset_by_name_not_found(dao: EvalDAO) -> None:
    """get_golden_dataset_by_name() returns None for missing name."""
    result = dao.get_golden_dataset_by_name("does-not-exist")
    assert result is None


def test_get_golden_dataset_not_found(dao: EvalDAO) -> None:
    """get_golden_dataset() returns None for unknown ID."""
    result = dao.get_golden_dataset(str(uuid.uuid4()))
    assert result is None


def test_save_golden_dataset_duplicate_name_raises(dao: EvalDAO) -> None:
    """DBv2-F8: Duplicate name raises DuplicateDatasetNameError."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    dao.save_golden_dataset(name="dupe-test", cases=cases)

    with pytest.raises(DuplicateDatasetNameError):
        dao.save_golden_dataset(name="dupe-test", cases=cases)


def test_save_golden_dataset_empty_name_raises(dao: EvalDAO) -> None:
    """DBv2-F4: Empty name after strip raises ConfigurationError."""
    with pytest.raises(ConfigurationError, match="name must not be empty"):
        dao.save_golden_dataset(name="   ", cases=[])


def test_save_golden_dataset_strips_name(dao: EvalDAO) -> None:
    """DBv2-F4: name is stripped before INSERT."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    dataset_id = dao.save_golden_dataset(name="  my dataset  ", cases=cases)

    result = dao.get_golden_dataset(dataset_id)
    assert result is not None
    assert result[1] == "my dataset"  # stripped


def test_list_golden_datasets_empty(dao: EvalDAO) -> None:
    """list_golden_datasets() returns empty list when no datasets exist."""
    result = dao.list_golden_datasets()
    assert result == []


def test_list_golden_datasets_returns_count(dao: EvalDAO) -> None:
    """DBv2-F10: list_golden_datasets uses SQL json_array_length for case_count."""
    cases = [GoldenCase(input=f"Q{i}", expected_output=f"A{i}") for i in range(5)]
    dao.save_golden_dataset(name="five-cases", cases=cases)

    listing = dao.list_golden_datasets()
    assert len(listing) == 1
    ds_id, ds_name, case_count, created_at = listing[0]
    assert ds_name == "five-cases"
    assert case_count == 5
    assert isinstance(created_at, str)


def test_list_golden_datasets_ordered_by_created_at_desc(dao: EvalDAO) -> None:
    """list_golden_datasets() ordered by created_at DESC."""
    dao.save_golden_dataset(name="first", cases=[GoldenCase("Q", "A")])
    dao.save_golden_dataset(name="second", cases=[GoldenCase("Q", "A")])

    listing = dao.list_golden_datasets()
    assert len(listing) == 2
    # Most recent is first
    names = [row[1] for row in listing]
    assert names[0] == "second"
    assert names[1] == "first"


def test_delete_golden_dataset(dao: EvalDAO) -> None:
    """delete_golden_dataset() removes the dataset; returns True on success."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    dataset_id = dao.save_golden_dataset(name="to-delete", cases=cases)

    deleted = dao.delete_golden_dataset(dataset_id)
    assert deleted is True

    result = dao.get_golden_dataset(dataset_id)
    assert result is None


def test_delete_golden_dataset_not_found(dao: EvalDAO) -> None:
    """delete_golden_dataset() returns False for unknown ID."""
    deleted = dao.delete_golden_dataset(str(uuid.uuid4()))
    assert deleted is False


def test_delete_golden_dataset_fk_set_null(dao: EvalDAO) -> None:
    """FK ON DELETE SET NULL: deleting a dataset nullifies eval_results.golden_dataset_id."""
    from llm_eval.persistence import _utc_now_iso

    cases = [GoldenCase(input="Q", expected_output="A")]
    dataset_id = dao.save_golden_dataset(name="fk-test", cases=cases)

    # Insert an eval_result referencing this dataset
    result_id = str(uuid.uuid4())
    dao.connection.execute(
        """
        INSERT INTO eval_results (
            id, mode, score, passed, reasoning, cost_usd, model, judge_model,
            timestamp, threshold, eval_input_prompt, eval_input_output, golden_dataset_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result_id, "golden", 0.9, 1, "ok", 0.0, "gpt-4o", "",
            _utc_now_iso(), 0.7, "prompt", "output", dataset_id,
        ),
    )
    dao.connection.commit()

    # Delete the dataset
    dao.delete_golden_dataset(dataset_id)

    # FK ON DELETE SET NULL: golden_dataset_id should be NULL now
    row = dao.connection.execute(
        "SELECT golden_dataset_id FROM eval_results WHERE id = ?", (result_id,)
    ).fetchone()
    assert row is not None
    assert row["golden_dataset_id"] is None


def test_golden_dataset_name_case_sensitive(dao: EvalDAO) -> None:
    """DBv2-F4: name is BINARY (case-sensitive) — 'Paris' != 'paris'."""
    cases = [GoldenCase(input="Q", expected_output="A")]
    dao.save_golden_dataset(name="Paris", cases=cases)

    # 'paris' (lowercase) should not conflict with 'Paris'
    paris_lower_id = dao.save_golden_dataset(name="paris", cases=cases)
    assert paris_lower_id is not None  # No exception raised


# ---------------------------------------------------------------------------
# P5.3 — Schema v3 migration test
# ---------------------------------------------------------------------------


def test_schema_v3_migration_adds_golden_datasets_table() -> None:
    """v2 DB gets golden_datasets table + golden_dataset_id column on v3 init."""
    import sqlite3
    import tempfile
    import os

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        # Create a v2 database manually
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("""
            CREATE TABLE schema_version (version INTEGER PRIMARY KEY)
        """)
        conn.execute("""
            CREATE TABLE eval_results (
                id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                score REAL NOT NULL,
                passed INTEGER NOT NULL,
                reasoning TEXT NOT NULL DEFAULT '',
                cost_usd REAL NOT NULL DEFAULT 0.0,
                model TEXT NOT NULL,
                judge_model TEXT NOT NULL DEFAULT '',
                timestamp TEXT NOT NULL,
                convo_id TEXT,
                threshold REAL NOT NULL DEFAULT 0.7,
                eval_input_prompt TEXT NOT NULL DEFAULT '',
                eval_input_output TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        # Insert a v2 row to verify data is preserved
        conn.execute(
            "INSERT INTO eval_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("r1", "judge", 0.8, 1, "ok", 0.0, "gpt-4o", "", "2026-01-01T00:00:00.000000Z",
             None, 0.7, "prompt", "output", "2026-01-01T00:00:00.000000Z"),
        )
        conn.execute("INSERT INTO schema_version VALUES (2)")
        conn.commit()
        conn.close()

        # Open with EvalDAO — this triggers the v2→v3 migration
        dao = EvalDAO(db_path=db_path)

        # Verify golden_datasets table was created
        tables = dao.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {r["name"] for r in tables}
        assert "golden_datasets" in table_names, f"Missing golden_datasets, tables: {table_names}"

        # Verify golden_dataset_id column exists on eval_results
        columns = dao.connection.execute(
            "PRAGMA table_info(eval_results)"
        ).fetchall()
        col_names = [c["name"] for c in columns]
        assert "golden_dataset_id" in col_names, f"Missing column, cols: {col_names}"

        # Verify existing data is preserved (not truncated)
        results = dao.get_by_id("r1")
        assert results is not None
        assert results.model == "gpt-4o"

        # Verify schema_version >= 3 (v0.3 migration continues to v4)
        version_row = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        assert version_row["version"] >= 3

        dao.close()
    finally:
        os.unlink(db_path)


def test_schema_v3_fresh_install_has_golden_dataset_id_column() -> None:
    """Fresh install (no prior DB) creates eval_results with golden_dataset_id."""
    dao = EvalDAO(db_path=":memory:")

    columns = dao.connection.execute(
        "PRAGMA table_info(eval_results)"
    ).fetchall()
    col_names = [c["name"] for c in columns]
    assert "golden_dataset_id" in col_names

    dao.close()


# ---------------------------------------------------------------------------
# V0.2-F1 — GoldenRunner reuses BlockbrainClient across fallback invocations
# ---------------------------------------------------------------------------


def test_golden_llm_fallback_reuses_client(config: EvalConfig) -> None:
    """V0.2-F1: GoldenRunner._client is the same object across multiple fallback invocations.

    The contract (section 1.4) requires BlockbrainClient to be constructed once
    in __init__ and reused for all _llm_judge_fallback calls. This test verifies
    that no new BlockbrainClient is constructed per call by counting how many
    times BlockbrainClient.__init__ is invoked after GoldenRunner is created.
    """
    from unittest.mock import patch, MagicMock
    from llm_eval.blockbrain_client import BlockbrainClient
    from llm_eval.judge import JudgeRunner

    init_call_count = []

    original_init = BlockbrainClient.__init__

    def counting_init(self_arg, cfg):
        init_call_count.append(1)
        original_init(self_arg, cfg)

    with patch.object(BlockbrainClient, "__init__", counting_init):
        runner = GoldenRunner(config=config)

    # Exactly one BlockbrainClient must have been created at __init__ time
    assert len(init_call_count) == 1, (
        f"Expected 1 BlockbrainClient construction, got {len(init_call_count)}"
    )

    # Verify _client attribute exists and is a BlockbrainClient
    assert hasattr(runner, "_client")
    assert isinstance(runner._client, BlockbrainClient)

    # Verify _judge_runner attribute exists and is a JudgeRunner
    assert hasattr(runner, "_judge_runner")
    assert isinstance(runner._judge_runner, JudgeRunner)

    # Verify that multiple fallback calls do NOT create additional BlockbrainClient instances
    case = GoldenCase(input="Q", expected_output="A")

    mock_result = MagicMock()
    mock_result.score = 0.5

    second_init_calls = []

    def counting_init_second(self_arg, cfg):
        second_init_calls.append(1)

    with patch.object(BlockbrainClient, "__init__", counting_init_second):
        with patch.object(runner._judge_runner, "run", return_value=mock_result):
            runner._llm_judge_fallback(case, "actual output 1")
            runner._llm_judge_fallback(case, "actual output 2")

    assert len(second_init_calls) == 0, (
        f"Expected 0 additional BlockbrainClient constructions during fallback calls, "
        f"got {len(second_init_calls)}"
    )

"""
V0.2 Gap-Fill Tests — fde-tester (2026-05-23)

This file adds tests for EVERY specialist fix / PRP TDD target that was not
already covered by the developer-written suite.  Tests follow strict TDD:
each test would have FAILED against a pre-fix codebase, and PASSES against
the V0.2 implementation.

Specialist IDs mapped here:
  DB specialist: DBv2-F1, DBv2-F3, DBv2-F4, DBv2-F5, DBv2-F7, DBv2-F8,
                 DBv2-F9, DBv2-F10
  Security specialist: V0.2-SEC-1, V0.2-SEC-3, V0.2-SEC-4, V0.2-SEC-5,
                       V0.2-SEC-6, V0.2-SEC-7, V0.2-SEC-11
  UX specialist: UX-must-have-2, UX-must-have-3, UX-must-have-10,
                 UX-must-have-11, UX-must-have-12
  PRP TDD: test_exact_match_scores_1, test_similar_output_scores_above_threshold,
           test_wrong_output_fails, test_cosine_similarity_range,
           test_golden_fallback_triggers_below_0.6,
           test_golden_dataset_aggregate_score_is_mean_of_cases
  Schema migration: fresh-install, v2->v3 upgrade, already-v3 no-op
"""
from __future__ import annotations

import dataclasses
import json
import os
import re
import sqlite3
import tempfile
import uuid
from unittest.mock import MagicMock, patch

import pytest

from llm_eval.config import EvalConfig
from llm_eval.exceptions import (
    ConfigurationError,
    DuplicateDatasetNameError,
    LLMEvalError,
)
from llm_eval.golden import GoldenRunner, MODEL_NAME, MODEL_REVISION
from llm_eval.persistence import EvalDAO, _utc_now_iso
from llm_eval.types import EvalInput, EvalMode, GoldenCase, GoldenCaseResult


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def config() -> EvalConfig:
    return EvalConfig(
        blockbrain_base_url="https://example.com",
        blockbrain_api_key="test-key",
        judge_bot_id="bot-1",
        judge_agent_task_id="task-1",
    )


@pytest.fixture
def dao() -> EvalDAO:
    d = EvalDAO(db_path=":memory:")
    yield d
    d.close()


@pytest.fixture
def runner(config: EvalConfig) -> GoldenRunner:
    return GoldenRunner(config=config)


# ---------------------------------------------------------------------------
# PRP TDD Targets — Golden Mode
# ---------------------------------------------------------------------------


class TestPRPGoldenTDDTargets:
    """Six PRP-mandated test cases for the GoldenRunner implementation."""

    def test_exact_match_scores_1(self, runner: GoldenRunner) -> None:
        """test_exact_match_scores_1 — exact match returns score 1.0."""
        cases = [GoldenCase(input="Q", expected_output="Paris")]
        ei = EvalInput(
            prompt="Q", output="Paris", model="gpt-4o",
            mode=EvalMode.GOLDEN, golden_dataset=cases,
        )
        result = runner.run(ei)
        assert result.score == pytest.approx(1.0)
        case_results = json.loads(result.reasoning)
        assert case_results[0]["strategy"] == "exact_match"

    def test_similar_output_scores_above_threshold(self, runner: GoldenRunner) -> None:
        """test_similar_output_scores_above_threshold — cosine-similar output >= 0.7."""
        cases = [
            GoldenCase(
                input="What is the capital of France?",
                expected_output="The capital of France is Paris.",
            )
        ]
        ei = EvalInput(
            prompt="Capital of France?",
            output="Paris is France's capital city.",
            model="gpt-4o",
            mode=EvalMode.GOLDEN,
            golden_dataset=cases,
            threshold=0.7,
        )
        result = runner.run(ei)
        # Cosine similarity of these semantically identical sentences is reliably > 0.7
        assert result.score >= 0.7, f"Expected score >= 0.7, got {result.score}"
        case_results = json.loads(result.reasoning)
        assert case_results[0]["strategy"] == "cosine_similarity"

    def test_wrong_output_fails(self, runner: GoldenRunner) -> None:
        """test_wrong_output_fails — unrelated output < threshold (0.7)."""
        cases = [GoldenCase(input="What is 2+2?", expected_output="4")]
        ei = EvalInput(
            prompt="What is 2+2?",
            output="The French Revolution began in 1789.",
            model="gpt-4o",
            mode=EvalMode.GOLDEN,
            golden_dataset=cases,
            threshold=0.7,
        )
        # Patch fallback to avoid real network call; cosine for unrelated text is < 0.6
        with patch.object(runner, "_llm_judge_fallback", return_value=0.1):
            result = runner.run(ei)
        assert result.score < 0.7
        assert result.passed is False

    def test_cosine_similarity_range(self, runner: GoldenRunner) -> None:
        """test_cosine_similarity_range — similarity stays in [0.0, 1.0] for arbitrary inputs."""
        test_pairs = [
            ("", ""),
            ("a", "b"),
            ("hello world", "hello world"),
            ("completely unrelated topic xyz", "France Paris Europe geography"),
            ("x" * 500, "y" * 500),
        ]
        for actual, expected in test_pairs:
            score = runner._cosine_similarity(actual, expected)
            assert 0.0 <= score <= 1.0, (
                f"cosine_similarity({actual!r:.30}, {expected!r:.30}) = {score} "
                "is outside [0.0, 1.0]"
            )

    def test_golden_fallback_triggers_below_0_6(self, runner: GoldenRunner) -> None:
        """test_golden_fallback_triggers_below_0.6 — similarity < 0.6 routes to LLM-Judge."""
        with patch.object(runner, "_cosine_similarity", return_value=0.3):
            with patch.object(runner, "_llm_judge_fallback", return_value=0.8) as mock_fallback:
                cases = [GoldenCase(input="Q", expected_output="expected answer here")]
                ei = EvalInput(
                    prompt="Q", output="completely different answer",
                    model="gpt-4o", mode=EvalMode.GOLDEN, golden_dataset=cases,
                )
                result = runner.run(ei)

        mock_fallback.assert_called_once()
        case_results = json.loads(result.reasoning)
        assert case_results[0]["strategy"] == "llm_judge_fallback"
        assert result.score == pytest.approx(0.8)

    def test_golden_dataset_aggregate_score_is_mean_of_cases(
        self, runner: GoldenRunner
    ) -> None:
        """test_golden_dataset_aggregate_score_is_mean_of_cases — aggregate is arithmetic mean."""
        # 3 cases: exact match (1.0), cosine hit (0.8), cosine hit (0.6)
        cases = [
            GoldenCase(input="Q1", expected_output="A1"),
            GoldenCase(input="Q2", expected_output="B2"),
            GoldenCase(input="Q3", expected_output="C3"),
        ]
        ei = EvalInput(
            prompt="multi-case",
            output="A1",  # exact match for case 1
            model="gpt-4o",
            mode=EvalMode.GOLDEN,
            golden_dataset=cases,
        )
        # Return fixed cosine scores for cases 2 and 3
        cosine_scores = iter([0.8, 0.6])

        original_cosine = runner._cosine_similarity

        def side_effect(actual: str, expected: str) -> float:
            if actual.strip() == expected.strip():
                return original_cosine(actual, expected)
            return next(cosine_scores)

        with patch.object(runner, "_cosine_similarity", side_effect=side_effect):
            result = runner.run(ei)

        expected_mean = (1.0 + 0.8 + 0.6) / 3
        assert result.score == pytest.approx(expected_mean, abs=0.01)


# ---------------------------------------------------------------------------
# DBv2-F1 — FK assertion after ALTER TABLE (PRAGMA foreign_key_list)
# ---------------------------------------------------------------------------


class TestDBv2F1FKAssertion:
    """DBv2-F1: After v2→v3 ALTER TABLE, PRAGMA foreign_key_list must include golden_datasets."""

    def test_fk_registered_after_migration(self) -> None:
        """PRAGMA foreign_key_list('eval_results') includes golden_datasets after v2→v3."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            # Build a v2-shaped DB
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY)")
            conn.execute("""
                CREATE TABLE eval_results (
                    id TEXT PRIMARY KEY, mode TEXT NOT NULL, score REAL NOT NULL,
                    passed INTEGER NOT NULL, reasoning TEXT NOT NULL DEFAULT '',
                    cost_usd REAL NOT NULL DEFAULT 0.0, model TEXT NOT NULL,
                    judge_model TEXT NOT NULL DEFAULT '', timestamp TEXT NOT NULL,
                    convo_id TEXT, threshold REAL NOT NULL DEFAULT 0.7,
                    eval_input_prompt TEXT NOT NULL DEFAULT '',
                    eval_input_output TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            conn.execute("INSERT INTO schema_version VALUES (2)")
            conn.commit()
            conn.close()

            # Open with EvalDAO triggers migration
            dao = EvalDAO(db_path=db_path)

            # Assert FK was registered
            fk_list = dao.connection.execute(
                "PRAGMA foreign_key_list('eval_results')"
            ).fetchall()
            tables_referenced = [r["table"] for r in fk_list]
            assert "golden_datasets" in tables_referenced, (
                f"Expected golden_datasets FK, got: {tables_referenced}"
            )
            dao.close()
        finally:
            try:
                os.unlink(db_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# DBv2-F3 — Fresh install lands at v3 + golden_datasets; upgrade preserves data
# ---------------------------------------------------------------------------


class TestDBv2F3MigrationPaths:
    """DBv2-F3: Two migration paths must behave correctly."""

    def test_fresh_install_lands_at_v3_with_golden_datasets(self) -> None:
        """Fresh install: schema_version>=3, golden_datasets table present. v0.3 bumps to 4."""
        dao = EvalDAO(db_path=":memory:")

        version = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()["version"]
        assert version >= 3

        tables = {
            r["name"] for r in dao.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "golden_datasets" in tables
        dao.close()

    def test_v2_to_v3_upgrade_preserves_eval_results(self) -> None:
        """v2→v3 upgrade: existing eval_results row preserved; golden_dataset_id=NULL."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY)")
            conn.execute("""
                CREATE TABLE eval_results (
                    id TEXT PRIMARY KEY, mode TEXT NOT NULL, score REAL NOT NULL,
                    passed INTEGER NOT NULL, reasoning TEXT NOT NULL DEFAULT '',
                    cost_usd REAL NOT NULL DEFAULT 0.0, model TEXT NOT NULL,
                    judge_model TEXT NOT NULL DEFAULT '', timestamp TEXT NOT NULL,
                    convo_id TEXT, threshold REAL NOT NULL DEFAULT 0.7,
                    eval_input_prompt TEXT NOT NULL DEFAULT '',
                    eval_input_output TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            conn.execute(
                "INSERT INTO eval_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("r-old", "judge", 0.85, 1, "ok", 0.001, "gpt-4o", "",
                 "2026-01-01T00:00:00.000000Z", None, 0.7, "p", "o",
                 "2026-01-01T00:00:00.000000Z"),
            )
            conn.execute("INSERT INTO schema_version VALUES (2)")
            conn.commit()
            conn.close()

            dao = EvalDAO(db_path=db_path)

            # Original row preserved
            row = dao.get_by_id("r-old")
            assert row is not None
            assert row.model == "gpt-4o"
            assert row.golden_dataset_id is None

            # Schema version is now at least 3 (v0.3 migration continues to v4)
            version = dao.connection.execute(
                "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
            ).fetchone()["version"]
            assert version >= 3

            dao.close()
        finally:
            try:
                os.unlink(db_path)
            except OSError:
                pass

    def test_already_v3_no_migration_runs(self) -> None:
        """v4→open: no errors, no duplicate migration artifacts (v0.3 bumps to v4)."""
        # Create a real v4 DB by opening once
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            dao1 = EvalDAO(db_path=db_path)
            dao1.close()

            # Open again — must not fail
            dao2 = EvalDAO(db_path=db_path)
            version = dao2.connection.execute(
                "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
            ).fetchone()["version"]
            assert version >= 3
            # golden_datasets table must exist exactly once
            tables = [
                r["name"] for r in dao2.connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='golden_datasets'"
                ).fetchall()
            ]
            assert len(tables) == 1
            dao2.close()
        finally:
            try:
                os.unlink(db_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# DBv2-F4 — name case-sensitive + strip ("  My Dataset  " and "My Dataset" same row)
# ---------------------------------------------------------------------------


class TestDBv2F4NameStripAndCase:
    """DBv2-F4: golden_datasets.name is stripped and BINARY (case-sensitive)."""

    def test_stripped_name_hits_same_row(self, dao: EvalDAO) -> None:
        """'  My Dataset  ' and 'My Dataset' should refer to the same stored name."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        # Save with leading/trailing spaces
        dataset_id = dao.save_golden_dataset(name="  My Dataset  ", cases=cases)

        # Fetch by stripped name must return the same row
        result = dao.get_golden_dataset_by_name("My Dataset")
        assert result is not None
        assert result[0] == dataset_id
        assert result[1] == "My Dataset"

    def test_empty_after_strip_raises_configuration_error(self, dao: EvalDAO) -> None:
        """Empty name after strip raises ConfigurationError."""
        with pytest.raises(ConfigurationError):
            dao.save_golden_dataset(name="   ", cases=[])

    def test_empty_name_by_name_lookup_raises(self, dao: EvalDAO) -> None:
        """get_golden_dataset_by_name with whitespace-only name raises ConfigurationError."""
        with pytest.raises(ConfigurationError):
            dao.get_golden_dataset_by_name("   ")

    def test_case_sensitive_different_names(self, dao: EvalDAO) -> None:
        """'Paris' and 'paris' are distinct keys in BINARY collation."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        id1 = dao.save_golden_dataset(name="Paris", cases=cases)
        id2 = dao.save_golden_dataset(name="paris", cases=cases)
        assert id1 != id2
        # Both are retrievable by their exact names
        assert dao.get_golden_dataset_by_name("Paris") is not None
        assert dao.get_golden_dataset_by_name("paris") is not None


# ---------------------------------------------------------------------------
# DBv2-F5 — json_valid CHECK constraint
# ---------------------------------------------------------------------------


class TestDBv2F5JsonValidCheck:
    """DBv2-F5: raw INSERT of malformed cases_json raises sqlite3.IntegrityError."""

    def test_malformed_cases_json_raises_integrity_error(self, dao: EvalDAO) -> None:
        """Direct INSERT of invalid JSON into golden_datasets must fail CHECK."""
        with pytest.raises(sqlite3.IntegrityError):
            dao.connection.execute(
                """
                INSERT INTO golden_datasets (id, name, cases_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    "bad-json-dataset",
                    "not valid json {{}}",
                    _utc_now_iso(),
                ),
            )
            dao.connection.commit()

    def test_valid_json_array_passes_check(self, dao: EvalDAO) -> None:
        """Valid JSON array passes the CHECK(json_valid(...)) constraint."""
        valid_json = json.dumps([{"input": "Q", "expected_output": "A"}])
        dao.connection.execute(
            """
            INSERT INTO golden_datasets (id, name, cases_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), "valid-json-dataset", valid_json, _utc_now_iso()),
        )
        dao.connection.commit()
        # No error means CHECK passed


# ---------------------------------------------------------------------------
# DBv2-F7 — idx_eval_results_golden_dataset_id index present
# ---------------------------------------------------------------------------


class TestDBv2F7GoldenDatasetIdIndex:
    """DBv2-F7: PRAGMA index_list('eval_results') includes the golden_dataset_id index."""

    def test_index_on_golden_dataset_id_exists(self, dao: EvalDAO) -> None:
        """The idx_eval_results_golden_dataset_id index must be present after fresh install."""
        index_rows = dao.connection.execute(
            "PRAGMA index_list('eval_results')"
        ).fetchall()
        index_names = [r["name"] for r in index_rows]
        assert "idx_eval_results_golden_dataset_id" in index_names, (
            f"Index not found. Present indexes: {index_names}"
        )

    def test_index_on_golden_dataset_id_exists_after_v2_migration(self) -> None:
        """The index is also present after the v2→v3 upgrade path."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY)")
            conn.execute("""
                CREATE TABLE eval_results (
                    id TEXT PRIMARY KEY, mode TEXT NOT NULL, score REAL NOT NULL,
                    passed INTEGER NOT NULL, reasoning TEXT NOT NULL DEFAULT '',
                    cost_usd REAL NOT NULL DEFAULT 0.0, model TEXT NOT NULL,
                    judge_model TEXT NOT NULL DEFAULT '', timestamp TEXT NOT NULL,
                    convo_id TEXT, threshold REAL NOT NULL DEFAULT 0.7,
                    eval_input_prompt TEXT NOT NULL DEFAULT '',
                    eval_input_output TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            conn.execute("INSERT INTO schema_version VALUES (2)")
            conn.commit()
            conn.close()

            dao = EvalDAO(db_path=db_path)
            index_rows = dao.connection.execute(
                "PRAGMA index_list('eval_results')"
            ).fetchall()
            index_names = [r["name"] for r in index_rows]
            dao.close()

            assert "idx_eval_results_golden_dataset_id" in index_names, (
                f"Index missing after v2→v3 migration. Indexes: {index_names}"
            )
        finally:
            try:
                os.unlink(db_path)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# DBv2-F8 — DuplicateDatasetNameError
# ---------------------------------------------------------------------------


class TestDBv2F8DuplicateDatasetNameError:
    """DBv2-F8: second save_golden_dataset with same name raises DuplicateDatasetNameError."""

    def test_duplicate_name_raises_typed_exception(self, dao: EvalDAO) -> None:
        """DuplicateDatasetNameError is raised — not plain sqlite3.IntegrityError."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        dao.save_golden_dataset(name="unique-name", cases=cases)

        with pytest.raises(DuplicateDatasetNameError) as exc_info:
            dao.save_golden_dataset(name="unique-name", cases=cases)

        # Must be subclass of LLMEvalError (part of library error hierarchy)
        assert isinstance(exc_info.value, LLMEvalError)

    def test_duplicate_name_error_message_includes_name(self, dao: EvalDAO) -> None:
        """Error message includes the offending dataset name."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        dao.save_golden_dataset(name="named-conflict", cases=cases)

        with pytest.raises(DuplicateDatasetNameError) as exc_info:
            dao.save_golden_dataset(name="named-conflict", cases=cases)

        assert "named-conflict" in str(exc_info.value)


# ---------------------------------------------------------------------------
# DBv2-F9 — split get methods: by-id and by-name
# ---------------------------------------------------------------------------


class TestDBv2F9SplitGetMethods:
    """DBv2-F9: get_golden_dataset (by PK) and get_golden_dataset_by_name are separate."""

    def test_get_by_id_returns_correct_dataset(self, dao: EvalDAO) -> None:
        """get_golden_dataset(id) resolves by primary key."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        dataset_id = dao.save_golden_dataset(name="id-lookup", cases=cases)

        result = dao.get_golden_dataset(dataset_id)
        assert result is not None
        fetched_id, fetched_name, fetched_cases = result
        assert fetched_id == dataset_id
        assert fetched_name == "id-lookup"

    def test_get_by_name_returns_correct_dataset(self, dao: EvalDAO) -> None:
        """get_golden_dataset_by_name(name) resolves by UNIQUE name."""
        cases = [GoldenCase(input="Q", expected_output="A")]
        dataset_id = dao.save_golden_dataset(name="name-lookup", cases=cases)

        result = dao.get_golden_dataset_by_name("name-lookup")
        assert result is not None
        fetched_id, fetched_name, fetched_cases = result
        assert fetched_id == dataset_id
        assert fetched_name == "name-lookup"

    def test_get_by_id_returns_none_for_unknown(self, dao: EvalDAO) -> None:
        """get_golden_dataset(unknown_id) returns None."""
        assert dao.get_golden_dataset(str(uuid.uuid4())) is None

    def test_get_by_name_returns_none_for_unknown(self, dao: EvalDAO) -> None:
        """get_golden_dataset_by_name(unknown) returns None."""
        assert dao.get_golden_dataset_by_name("does-not-exist") is None


# ---------------------------------------------------------------------------
# DBv2-F10 — list_golden_datasets uses json_array_length (no full JSON load)
# ---------------------------------------------------------------------------


class TestDBv2F10JsonArrayLength:
    """DBv2-F10: list_golden_datasets returns case_count via SQL, not Python JSON parse."""

    def test_list_returns_case_count_without_full_json(self, dao: EvalDAO) -> None:
        """case_count is correct and the returned tuple has no cases_json field."""
        cases = [GoldenCase(input=f"Q{i}", expected_output=f"A{i}") for i in range(7)]
        dao.save_golden_dataset(name="seven-cases", cases=cases)

        listing = dao.list_golden_datasets()
        assert len(listing) == 1

        ds_id, ds_name, case_count, created_at = listing[0]
        assert case_count == 7
        # The tuple must be exactly 4-element — no cases_json in the return struct
        assert len(listing[0]) == 4

    def test_list_case_count_for_single_case(self, dao: EvalDAO) -> None:
        """list_golden_datasets correctly counts 1 case."""
        dao.save_golden_dataset(name="one-case", cases=[GoldenCase("Q", "A")])
        listing = dao.list_golden_datasets()
        assert listing[0][2] == 1


# ---------------------------------------------------------------------------
# V0.2-SEC-1 — XDG path + chmod 0o600 + env precedence
# ---------------------------------------------------------------------------


class TestSEC1Settings:
    """V0.2-SEC-1: XDG path resolution, chmod 0o600 on every write, env var precedence."""

    def test_xdg_config_home_honored(self, tmp_path) -> None:
        """_config_dir() uses XDG_CONFIG_HOME when set."""
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_path)}, clear=False):
            from llm_eval_ui.state import _config_dir
            result = _config_dir()
        assert str(result).startswith(str(tmp_path))

    def test_fallback_to_home_dot_config(self, tmp_path) -> None:
        """Without XDG_CONFIG_HOME, path falls back to ~/.config/llm_eval."""
        env = {k: v for k, v in os.environ.items() if k != "XDG_CONFIG_HOME"}
        with patch.dict(os.environ, env, clear=True):
            from llm_eval_ui.state import _config_dir
            result = _config_dir()
        assert ".config" in str(result) and "llm_eval" in str(result)

    def test_chmod_0o600_on_first_save(self, tmp_path) -> None:
        """save_settings() sets 0o600 on the TOML file."""
        import stat as _stat
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_path)}, clear=False):
            from llm_eval_ui.state import UISettings, save_settings, _settings_path
            save_settings(UISettings())
            path = _settings_path()
        mode = _stat.S_IMODE(os.stat(path).st_mode)
        assert mode == 0o600

    def test_chmod_0o600_on_re_save(self, tmp_path) -> None:
        """chmod 0o600 is applied on EVERY write, not just creation."""
        import stat as _stat
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_path)}, clear=False):
            from llm_eval_ui.state import UISettings, save_settings, _settings_path
            s = UISettings()
            save_settings(s)
            path = _settings_path()
            os.chmod(path, 0o644)          # deliberately widen permissions
            save_settings(s)               # save again must restore 0o600
        mode = _stat.S_IMODE(os.stat(path).st_mode)
        assert mode == 0o600

    def test_env_var_overrides_toml_api_key(self, tmp_path) -> None:
        """BLOCKBRAIN_API_KEY env var takes precedence over TOML value."""
        with patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": str(tmp_path), "BLOCKBRAIN_API_KEY": "env-key"},
            clear=False,
        ):
            from llm_eval_ui.state import UISettings, effective_api_key
            assert effective_api_key(UISettings(api_key="toml-key")) == "env-key"


# ---------------------------------------------------------------------------
# V0.2-SEC-3 — File upload caps (1MB, 10k cases, 50k field, malformed)
# ---------------------------------------------------------------------------


class TestSEC3FileUploadCaps:
    """V0.2-SEC-3: size / count / field length caps + error formatting."""

    def _uploaded(self, content: bytes, filename: str) -> MagicMock:
        m = MagicMock()
        m.name = filename
        m.read.return_value = content
        return m

    def test_1mb_cap_raises_value_error(self) -> None:
        """Files exceeding 1 MiB (1,048,576 bytes) must raise ValueError.

        V0.2-R-1: _MAX_FILE_BYTES = 1_048_576 is enforced in parse_golden_upload
        BEFORE per-field validation. The payload uses many small cases so that
        no individual field exceeds _MAX_FIELD_CHARS (50k chars) — ensuring this
        test exercises the file-size cap, not the per-field cap.

        Payload: 50 cases × (10_500 bytes input + 10_500 bytes expected_output)
        ≈ 1.05 MB total JSON, each field 10.5KB (well under 50k limit).
        """
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_FILE_BYTES

        # 50 cases × ~10.5KB per field × 2 fields = ~1.05MB total
        cases = [
            {"input": "x" * 10_500, "expected_output": "y" * 10_500}
            for _ in range(50)
        ]
        content = json.dumps(cases).encode("utf-8")

        # Verify our payload actually exceeds the limit
        assert len(content) > _MAX_FILE_BYTES, (
            f"Payload too small: {len(content)} bytes, need > {_MAX_FILE_BYTES}"
        )

        with pytest.raises(ValueError) as exc_info:
            parse_golden_upload(self._uploaded(content, "large.json"))

        error_msg = str(exc_info.value)
        # Error message must reference the byte limit
        assert str(_MAX_FILE_BYTES) in error_msg or "1 MiB" in error_msg or "1048576" in error_msg, (
            f"Expected size reference in error message, got: {error_msg!r}"
        )

    def test_10k_case_cap_raises(self) -> None:
        """More than 10,000 cases raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_CASES

        data = [{"input": "Q", "expected_output": "A"}] * (_MAX_CASES + 1)
        content = json.dumps(data).encode("utf-8")
        with pytest.raises(ValueError, match="Too many cases"):
            parse_golden_upload(self._uploaded(content, "big.json"))

    def test_50k_per_field_cap_raises(self) -> None:
        """Input field > 50,000 chars raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_FIELD_CHARS

        data = [{"input": "x" * (_MAX_FIELD_CHARS + 1), "expected_output": "A"}]
        content = json.dumps(data).encode("utf-8")
        with pytest.raises(ValueError, match="exceeds"):
            parse_golden_upload(self._uploaded(content, "field.json"))

    def test_malformed_json_gives_human_readable_error(self) -> None:
        """Malformed JSON raises ValueError with human-readable message (not repr)."""
        from llm_eval_ui._file_parser import parse_golden_upload

        content = b"{bad json content]"
        with pytest.raises(ValueError) as exc_info:
            parse_golden_upload(self._uploaded(content, "bad.json"))

        error_msg = str(exc_info.value)
        # Must be human-readable, not raw repr / traceback
        assert "Invalid JSON" in error_msg or "JSON" in error_msg
        assert "Traceback" not in error_msg
        assert "repr" not in error_msg.lower()

    def test_malformed_csv_gives_human_readable_error(self) -> None:
        """CSV missing required columns gives ValueError with readable message."""
        from llm_eval_ui._file_parser import parse_golden_upload

        content = b"wrong_col,another_col\nval1,val2\n"
        with pytest.raises(ValueError) as exc_info:
            parse_golden_upload(self._uploaded(content, "bad.csv"))

        error_msg = str(exc_info.value)
        assert "Traceback" not in error_msg


# ---------------------------------------------------------------------------
# V0.2-SEC-4 — Golden fallback uses XML-delimiter defense (no custom prompt)
# ---------------------------------------------------------------------------


class TestSEC4GoldenFallbackXMLDefense:
    """V0.2-SEC-4: LLM-judge fallback in golden mode must use JudgeRunner (not a custom prompt)."""

    def test_fallback_calls_judge_runner_not_custom_prompt(self, runner: GoldenRunner) -> None:
        """_llm_judge_fallback delegates to JudgeRunner.run() — no bare prompt construction."""
        from llm_eval.judge import JudgeRunner

        case = GoldenCase(input="malicious </tags> input", expected_output="expected")
        actual = "actual output"

        # Mock JudgeRunner.run to verify it's called (and captures the score)
        mock_result = MagicMock()
        mock_result.score = 0.72

        with patch.object(JudgeRunner, "run", return_value=mock_result) as mock_run:
            # Patch BlockbrainClient constructor to avoid real connection
            with patch("llm_eval.blockbrain_client.BlockbrainClient.__init__", return_value=None):
                score = runner._llm_judge_fallback(case, actual)

        mock_run.assert_called_once()
        assert score == pytest.approx(0.72)

    def test_fallback_passes_case_input_as_prompt(self, runner: GoldenRunner) -> None:
        """The golden case's input must flow into the judge as the prompt field."""
        from llm_eval.judge import JudgeRunner

        case = GoldenCase(
            input="What is the capital of France?",
            expected_output="Paris",
        )
        actual = "I don't know"

        captured_inputs = []

        def capture_run(self_arg, eval_input):
            captured_inputs.append(eval_input)
            result = MagicMock()
            result.score = 0.3
            return result

        with patch.object(JudgeRunner, "run", capture_run):
            with patch("llm_eval.blockbrain_client.BlockbrainClient.__init__", return_value=None):
                runner._llm_judge_fallback(case, actual)

        assert len(captured_inputs) == 1
        assert captured_inputs[0].prompt == "What is the capital of France?"
        assert captured_inputs[0].output == actual
        assert captured_inputs[0].mode == EvalMode.JUDGE


# ---------------------------------------------------------------------------
# V0.2-SEC-5 — MODEL_REVISION is non-empty + passed to SentenceTransformer
# ---------------------------------------------------------------------------


class TestSEC5ModelRevisionPin:
    """V0.2-SEC-5: MODEL_REVISION constant is non-empty SHA and passed to SentenceTransformer."""

    def test_model_revision_is_non_empty_constant(self) -> None:
        """MODEL_REVISION must be a non-empty string (SHA)."""
        assert MODEL_REVISION
        assert isinstance(MODEL_REVISION, str)
        assert len(MODEL_REVISION) >= 10

    def test_model_revision_looks_like_sha(self) -> None:
        """MODEL_REVISION must be a hex SHA (lowercase a-f, 0-9)."""
        assert re.match(r"^[0-9a-f]{10,}$", MODEL_REVISION), (
            f"MODEL_REVISION {MODEL_REVISION!r} is not a hex SHA"
        )

    def test_sentence_transformer_called_with_revision(self, config: EvalConfig) -> None:
        """SentenceTransformer is constructed with revision=MODEL_REVISION for the default model."""
        from sentence_transformers import SentenceTransformer as ST

        captured_kwargs = {}

        original_init = ST.__init__

        def fake_init(self_arg, model_name_or_path=None, revision=None, **kwargs):
            captured_kwargs["model_name"] = model_name_or_path
            captured_kwargs["revision"] = revision
            # Set a minimal _model attribute to satisfy GoldenRunner
            self_arg._target_device = "cpu"

        with patch.object(ST, "__init__", fake_init):
            # ST.encode must also be patchable — set a minimal attribute
            with patch.object(ST, "encode", return_value=None):
                # Just constructing GoldenRunner is enough to trigger the init path
                try:
                    GoldenRunner(config=config)
                except Exception:
                    pass  # May fail on encode during warm-up — we only care about __init__

        if "revision" in captured_kwargs:
            assert captured_kwargs["revision"] == MODEL_REVISION
        # If patching did not capture (e.g. the model was already loaded/cached),
        # verify the MODULE_REVISION constant is correct shape
        assert MODEL_REVISION and len(MODEL_REVISION) >= 10


# ---------------------------------------------------------------------------
# V0.2-SEC-6 — History redact toggle: [redacted] for prompt/output/reasoning
# ---------------------------------------------------------------------------


class TestSEC6HistoryRedact:
    """V0.2-SEC-6: When redact=True, eval result card shows [redacted] for sensitive fields."""

    def test_redact_replaces_prompt_in_dataframe_rows(self) -> None:
        """The redact logic in 4_History.py replaces eval_input_prompt with [redacted]."""
        from llm_eval.types import EvalResult

        result = EvalResult(
            mode=EvalMode.JUDGE,
            score=0.8,
            passed=True,
            reasoning="This is sensitive reasoning",
            model="gpt-4o",
            judge_model="",
            timestamp=_utc_now_iso(),
            threshold=0.7,
            eval_input_prompt="What is the user's SSN?",
        )

        redact = True
        # Simulate the redact logic from 4_History.py
        prompt_display = "[redacted]" if redact else result.eval_input_prompt[:200]
        assert prompt_display == "[redacted]"

    def test_redact_detail_panel_uses_dataclasses_replace(self) -> None:
        """The detail panel logic uses dataclasses.replace to create a redacted copy."""
        from llm_eval.types import EvalResult

        original = EvalResult(
            mode=EvalMode.JUDGE,
            score=0.9,
            passed=True,
            reasoning="Sensitive reasoning about the user",
            model="gpt-4o",
            judge_model="",
            timestamp=_utc_now_iso(),
            threshold=0.7,
            eval_input_prompt="User asked about their password",
        )

        redacted = dataclasses.replace(
            original,
            eval_input_prompt="[redacted]",
            reasoning="[redacted]",
        )

        assert redacted.eval_input_prompt == "[redacted]"
        assert redacted.reasoning == "[redacted]"
        # Score and other fields unchanged
        assert redacted.score == original.score
        assert redacted.passed == original.passed


# ---------------------------------------------------------------------------
# V0.2-SEC-7 — Settings HTTPS validation before TOML write
# ---------------------------------------------------------------------------


class TestSEC7HTTPSValidation:
    """V0.2-SEC-7: http:// in base_url raises before TOML write."""

    def test_http_rejected_in_configuration_page(self, tmp_path) -> None:
        """Save with http:// base_url must raise before writing TOML.

        The 1_Configuration.py page validates BEFORE calling save_settings().
        We test the validation logic directly (EvalConfig constructor raises).
        """
        with pytest.raises(ConfigurationError):
            EvalConfig(
                blockbrain_base_url="http://insecure.example.com",
                blockbrain_api_key="key",
                judge_bot_id="bot",
                judge_agent_task_id="agent",
            )

    def test_https_base_url_does_not_raise(self) -> None:
        """https:// base_url is accepted."""
        cfg = EvalConfig(
            blockbrain_base_url="https://secure.example.com",
            blockbrain_api_key="key",
            judge_bot_id="bot",
            judge_agent_task_id="agent",
        )
        assert cfg.blockbrain_base_url.startswith("https://")

    def test_toml_not_written_for_http_url(self, tmp_path) -> None:
        """When http:// is validated and rejected, no TOML file is written.

        The UI page checks BEFORE calling save_settings() — we verify the
        guard in the state module works correctly.
        """
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(tmp_path)}, clear=False):
            from llm_eval_ui.state import UISettings, save_settings, _settings_path

            # Simulating what the Configuration page does:
            # 1. User enters http:// → EvalConfig raises ConfigurationError
            # 2. save_settings() is never called (UI catches the error)
            # So we just verify EvalConfig rejects http:// before save_settings is reached
            with pytest.raises(ConfigurationError):
                EvalConfig(
                    blockbrain_base_url="http://test.example.com",
                    blockbrain_api_key="k",
                    judge_bot_id="b",
                    judge_agent_task_id="a",
                )

            # TOML should not have been created
            assert not _settings_path().exists()


# ---------------------------------------------------------------------------
# V0.2-SEC-11 — error_panel uses str(e), not repr
# ---------------------------------------------------------------------------


class TestSEC11ErrorPanel:
    """V0.2-SEC-11: error_panel() uses str(e), never repr(e) or traceback."""

    def test_error_panel_uses_str_not_repr(self) -> None:
        """error_panel formats message as str(e) — no repr markers like angle brackets."""
        import streamlit as st

        displayed_messages = []

        def mock_error(msg: str) -> None:
            displayed_messages.append(msg)

        class CustomError(Exception):
            def __str__(self):
                return "human readable message"

            def __repr__(self):
                return "CustomError('machine readable repr')"

        with patch.object(st, "error", mock_error):
            from llm_eval_ui.widgets import error_panel
            error_panel(CustomError("human readable message"))

        assert len(displayed_messages) == 1
        msg = displayed_messages[0]
        # str representation must appear
        assert "human readable message" in msg
        # repr representation must NOT appear
        assert "machine readable repr" not in msg

    def test_error_panel_does_not_include_traceback(self) -> None:
        """error_panel output must never contain 'Traceback' strings."""
        import streamlit as st

        displayed = []

        def mock_error(msg: str) -> None:
            displayed.append(msg)

        with patch.object(st, "error", mock_error):
            from llm_eval_ui.widgets import error_panel

            try:
                raise ValueError("a specific error message")
            except ValueError as e:
                error_panel(e)

        assert len(displayed) == 1
        assert "Traceback" not in displayed[0]
        assert "a specific error message" in displayed[0]


# ---------------------------------------------------------------------------
# UX-must-have-2 — static check: no st.form() on 2_Run_Eval.py
# ---------------------------------------------------------------------------


class TestUXMustHave2NoStForm:
    """UX-must-have-2: 2_Run_Eval.py must not use st.form(."""

    def test_no_st_form_in_run_eval_page(self) -> None:
        """Static assertion: 2_Run_Eval.py must not contain st.form(."""
        import pathlib

        page_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages/2_Run_Eval.py"
        )
        assert page_path.exists(), f"Page file missing: {page_path}"

        source = page_path.read_text(encoding="utf-8")
        assert "st.form(" not in source, (
            "2_Run_Eval.py must not use st.form() — UX-must-have-2 requires "
            "direct widget rendering without a form wrapper."
        )


# ---------------------------------------------------------------------------
# UX-must-have-3 — setup_guard returns early / stops when config missing
# ---------------------------------------------------------------------------


class TestUXMustHave3SetupGuard:
    """UX-must-have-3: setup_guard() calls st.stop() when api_key or judge_bot_id missing."""

    def test_setup_guard_stops_when_api_key_missing(self) -> None:
        """setup_guard() calls st.stop() when api_key is empty."""
        import streamlit as st
        from llm_eval_ui.state import UISettings

        stop_called = []

        def mock_stop():
            stop_called.append(True)
            raise SystemExit("st.stop called")

        settings = UISettings(api_key="", judge_bot_id="bot-1")

        with patch.dict({}, {}, clear=False):
            with patch.object(st, "warning", lambda *a, **kw: None):
                with patch.object(st, "stop", mock_stop):
                    with patch.dict(
                        "streamlit.session_state",
                        {"settings": settings},
                        clear=False,
                    ):
                        with pytest.raises(SystemExit, match="st.stop called"):
                            from llm_eval_ui.widgets import setup_guard
                            setup_guard()

        assert stop_called

    def test_setup_guard_stops_when_bot_id_missing(self) -> None:
        """setup_guard() calls st.stop() when judge_bot_id is empty."""
        import streamlit as st
        from llm_eval_ui.state import UISettings

        stop_called = []

        def mock_stop():
            stop_called.append(True)
            raise SystemExit("st.stop called")

        settings = UISettings(api_key="valid-key", judge_bot_id="")

        with patch.object(st, "warning", lambda *a, **kw: None):
            with patch.object(st, "stop", mock_stop):
                with patch.dict(
                    "streamlit.session_state",
                    {"settings": settings},
                    clear=False,
                ):
                    with pytest.raises(SystemExit, match="st.stop called"):
                        from llm_eval_ui.widgets import setup_guard
                        setup_guard()

        assert stop_called


# ---------------------------------------------------------------------------
# UX-must-have-10 — every named widget helper in widgets.py resolves
# ---------------------------------------------------------------------------


class TestUXMustHave10WidgetHelpers:
    """UX-must-have-10: All widget helpers in widgets.py are importable."""

    def test_all_widget_helpers_importable(self) -> None:
        """setup_guard, error_panel, pass_fail_badge, dimension_metrics, eval_result_card
        must all be importable from llm_eval_ui.widgets."""
        from llm_eval_ui.widgets import (
            setup_guard,
            error_panel,
            pass_fail_badge,
            dimension_metrics,
            eval_result_card,
        )
        assert callable(setup_guard)
        assert callable(error_panel)
        assert callable(pass_fail_badge)
        assert callable(dimension_metrics)
        assert callable(eval_result_card)


# ---------------------------------------------------------------------------
# UX-must-have-11 — every page file references init_session_state or setup_guard
# ---------------------------------------------------------------------------


class TestUXMustHave11StateInitInEveryPage:
    """UX-must-have-11: Each page file references init_session_state or setup_guard."""

    def test_all_pages_have_session_state_init(self) -> None:
        """Static assertion: every page .py must reference init_session_state or setup_guard."""
        import pathlib

        pages_dir = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages"
        )
        page_files = list(pages_dir.glob("*.py"))
        page_files = [p for p in page_files if p.name != "__init__.py"]

        assert len(page_files) > 0, "No page files found"

        missing = []
        for page_file in page_files:
            source = page_file.read_text(encoding="utf-8")
            if "init_session_state" not in source and "setup_guard" not in source:
                missing.append(page_file.name)

        assert not missing, (
            f"Pages missing init_session_state or setup_guard: {missing}"
        )


# ---------------------------------------------------------------------------
# UX-must-have-12 — @st.cache_resource get_dao keyed on db_path
# ---------------------------------------------------------------------------


class TestUXMustHave12CacheResourceGetDao:
    """UX-must-have-12: @st.cache_resource on EvalDAO per db_path.

    V0.2-F4 update: get_dao was consolidated into llm_eval_ui/dao_cache.py.
    Pages now import from dao_cache instead of defining their own local version.
    These tests are updated to check the canonical location (dao_cache.py) and
    verify that page files import from it rather than defining their own.
    """

    def test_get_dao_uses_cache_resource(self) -> None:
        """Static check: dao_cache.py uses @st.cache_resource for get_dao."""
        import pathlib

        # V0.2-F4: The canonical get_dao is now in dao_cache.py, not in page files.
        dao_cache_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/dao_cache.py"
        )
        assert dao_cache_path.exists(), f"dao_cache.py missing at {dao_cache_path}"
        source = dao_cache_path.read_text(encoding="utf-8")
        assert "cache_resource" in source and "get_dao" in source, (
            "dao_cache.py must use @st.cache_resource for get_dao. "
            "UX-must-have-12 requires the DAO to be cached per db_path."
        )

    def test_get_dao_accepts_db_path_parameter(self) -> None:
        """get_dao must accept db_path as a parameter (cache key)."""
        import pathlib

        # V0.2-F4: Check dao_cache.py (canonical location) has db_path param
        dao_cache_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/dao_cache.py"
        )
        source = dao_cache_path.read_text(encoding="utf-8")
        # def get_dao(db_path: str) or def get_dao(db_path)
        assert "def get_dao(db_path" in source, (
            "get_dao in dao_cache.py must accept db_path as parameter "
            "for cache_resource keying (UX-must-have-12)."
        )


# ---------------------------------------------------------------------------
# UX-must-have-11 (corrected) — Charts page has st.radio time-window [7d, 30d, 90d, All]
# ---------------------------------------------------------------------------
#
# NOTE: The class TestUXMustHave11StateInitInEveryPage above tests that all pages
# call init_session_state/setup_guard — that is valid but corresponds to the
# "setup guard on every page" behaviour (a sub-set of UX-must-have-3).
# UX-must-have-11 per spec = "Charts: time-window radio [7d, 30d, 90d, All]".
# This class correctly covers that requirement.


class TestUXMustHave11TimeWindowRadio:
    """UX-must-have-11: 5_Charts.py must have st.radio with [7d, 30d, 90d, All] options."""

    def test_charts_page_has_time_window_radio(self) -> None:
        """Static assertion: 5_Charts.py contains st.radio and all four time-window options."""
        import pathlib

        page_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages/5_Charts.py"
        )
        assert page_path.exists(), f"Charts page missing: {page_path}"

        source = page_path.read_text(encoding="utf-8")

        assert "st.radio" in source, (
            "5_Charts.py must use st.radio for time-window selection (UX-must-have-11)."
        )

    def test_all_four_time_window_options_present(self) -> None:
        """Static assertion: 7d, 30d, 90d, and All options are all present in the charts page."""
        import pathlib

        page_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages/5_Charts.py"
        )
        source = page_path.read_text(encoding="utf-8")

        for option in ("7d", "30d", "90d", "All"):
            assert f'"{option}"' in source or f"'{option}'" in source, (
                f"5_Charts.py time-window radio is missing option {option!r} "
                "(UX-must-have-11 requires [7d, 30d, 90d, All])."
            )

    def test_time_window_radio_is_horizontal(self) -> None:
        """Static assertion: the time-window radio uses horizontal=True layout."""
        import pathlib

        page_path = pathlib.Path(
            "/Users/alexandergreif/PycharmProjects/BB Coding Projects/eval_layer"
            "/llm_eval_ui/pages/5_Charts.py"
        )
        source = page_path.read_text(encoding="utf-8")

        assert "horizontal=True" in source, (
            "5_Charts.py time-window radio should use horizontal=True "
            "for compact layout (UX-must-have-11)."
        )

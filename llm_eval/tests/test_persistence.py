"""
Tests for llm_eval/persistence.py — SQLite DAO.
"""
from __future__ import annotations

import uuid

import pytest

from llm_eval.persistence import EvalDAO, _utc_now_iso
from llm_eval.types import (
    EvalDimensions,
    EvalInput,
    EvalMode,
    EvalResult,
    HallucinationRisk,
    TokenUsage,
)


def _make_result(
    convo_id: str = "convo-1",
    model: str = "gpt-4o",
    judge_model: str = "gpt-4o",
    score: float = 0.85,
    passed: bool = True,
    timestamp: str | None = None,
) -> EvalResult:
    return EvalResult(
        mode=EvalMode.JUDGE,
        score=score,
        passed=passed,
        reasoning="Looks good",
        cost_usd=0.001,
        model=model,
        judge_model=judge_model,
        timestamp=timestamp or _utc_now_iso(),
        convo_id=convo_id,
        threshold=0.7,
        eval_input_prompt="What is 2+2?",
        dimensions=EvalDimensions(
            accuracy=0.9,
            consistency=0.8,
            task_success=0.85,
            hallucination_risk=HallucinationRisk.LOW,
        ),
        token_usage=TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150),
    )


def _make_input(prompt: str = "What is 2+2?", output: str = "4") -> EvalInput:
    return EvalInput(prompt=prompt, output=output, model="gpt-4o")


@pytest.fixture
def dao() -> EvalDAO:
    """In-memory DAO for testing."""
    d = EvalDAO(db_path=":memory:")
    yield d
    d.close()


class TestSchemaCreation:
    def test_schema_creation(self, dao: EvalDAO) -> None:
        row = dao.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='eval_results'"
        ).fetchone()
        assert row is not None

    def test_schema_version_table_exists(self, dao: EvalDAO) -> None:
        row = dao.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
        ).fetchone()
        assert row is not None

    def test_schema_version_is_at_least_3(self, dao: EvalDAO) -> None:
        """V0.2+: schema version is at least 3 (golden_datasets); v0.3 bumps to 4."""
        row = dao.connection.execute(
            "SELECT MAX(version) as v FROM schema_version"
        ).fetchone()
        assert row["v"] >= 3


class TestSaveAndGetById:
    def test_save_and_get_by_id(self, dao: EvalDAO) -> None:
        result = _make_result()
        eval_input = _make_input()
        dao.save(result, eval_input)

        fetched = dao.get_by_id(result.id)
        assert fetched is not None
        assert fetched.id == result.id
        assert fetched.score == result.score
        assert fetched.passed == result.passed
        assert fetched.model == result.model
        assert fetched.convo_id == result.convo_id

    def test_get_by_id_not_found(self, dao: EvalDAO) -> None:
        assert dao.get_by_id("nonexistent-uuid") is None

    def test_dimensions_round_trip(self, dao: EvalDAO) -> None:
        result = _make_result()
        dao.save(result, _make_input())
        fetched = dao.get_by_id(result.id)
        assert fetched is not None
        assert fetched.dimensions is not None
        assert fetched.dimensions.accuracy == 0.9
        assert fetched.dimensions.hallucination_risk == HallucinationRisk.LOW

    def test_token_usage_round_trip(self, dao: EvalDAO) -> None:
        result = _make_result()
        dao.save(result, _make_input())
        fetched = dao.get_by_id(result.id)
        assert fetched is not None
        assert fetched.token_usage is not None
        assert fetched.token_usage.prompt_tokens == 100


class TestGetByConvoId:
    def test_get_by_convo_id(self, dao: EvalDAO) -> None:
        r1 = _make_result(convo_id="convo-abc")
        r2 = _make_result(convo_id="convo-abc", judge_model="gpt-4o-mini")
        dao.save(r1, _make_input())
        dao.save(r2, _make_input())

        results = dao.get_by_convo_id("convo-abc")
        assert len(results) == 2

    def test_get_by_convo_id_empty(self, dao: EvalDAO) -> None:
        assert dao.get_by_convo_id("convo-does-not-exist") == []


class TestGetByModel:
    def test_get_by_model(self, dao: EvalDAO) -> None:
        dao.save(_make_result(model="gpt-4o", convo_id="c1"), _make_input())
        dao.save(_make_result(model="gpt-4o-mini", convo_id="c2"), _make_input())

        results = dao.get_by_model("gpt-4o")
        assert len(results) == 1
        assert results[0].model == "gpt-4o"

    def test_get_by_model_with_since(self, dao: EvalDAO) -> None:
        early = "2026-01-01T00:00:00.000000Z"
        late = "2026-06-01T00:00:00.000000Z"
        dao.save(_make_result(model="gpt-4o", convo_id="c1", timestamp=early), _make_input())
        dao.save(_make_result(model="gpt-4o", convo_id="c2", timestamp=late), _make_input())

        # Only the late result
        results = dao.get_by_model("gpt-4o", since="2026-05-01T00:00:00.000000Z")
        assert len(results) == 1
        assert results[0].timestamp == late


class TestGetSince:
    def test_get_since(self, dao: EvalDAO) -> None:
        early = "2026-01-01T00:00:00.000000Z"
        late = "2026-06-01T00:00:00.000000Z"
        dao.save(_make_result(convo_id="c1", timestamp=early), _make_input())
        dao.save(_make_result(convo_id="c2", judge_model="gpt-4o-mini", timestamp=late), _make_input())

        results = dao.get_since("2026-05-01T00:00:00.000000Z")
        assert len(results) == 1
        assert results[0].timestamp == late


class TestGetPassRate:
    def test_get_pass_rate_all_pass(self, dao: EvalDAO) -> None:
        dao.save(_make_result(convo_id="c1", score=0.9, passed=True), _make_input())
        dao.save(_make_result(convo_id="c2", judge_model="gpt-4o-mini", score=0.8, passed=True), _make_input())
        assert dao.get_pass_rate() == 1.0

    def test_get_pass_rate_mixed(self, dao: EvalDAO) -> None:
        dao.save(_make_result(convo_id="c1", score=0.9, passed=True), _make_input())
        dao.save(_make_result(convo_id="c2", judge_model="gpt-4o-mini", score=0.5, passed=False), _make_input())
        assert dao.get_pass_rate() == 0.5

    def test_get_pass_rate_empty(self, dao: EvalDAO) -> None:
        assert dao.get_pass_rate() == 0.0

    def test_get_pass_rate_by_model(self, dao: EvalDAO) -> None:
        dao.save(_make_result(model="gpt-4o", convo_id="c1", score=0.9, passed=True), _make_input())
        dao.save(_make_result(model="gpt-4o-mini", convo_id="c2", score=0.5, passed=False), _make_input())
        assert dao.get_pass_rate(model="gpt-4o") == 1.0
        assert dao.get_pass_rate(model="gpt-4o-mini") == 0.0


class TestSaveIdempotent:
    def test_save_idempotent_on_id(self, dao: EvalDAO) -> None:
        """Saving the same EvalResult object twice (same UUID) is a no-op (replace)."""
        result = _make_result(convo_id="c1")
        dao.save(result, _make_input())
        # Modify in memory and save again — should replace, not duplicate
        result.score = 0.99
        result.passed = True
        dao.save(result, _make_input())

        rows = dao.connection.execute(
            "SELECT COUNT(*) as cnt FROM eval_results WHERE id = ?", (result.id,)
        ).fetchone()
        assert rows["cnt"] == 1

    def test_save_multi_turn_inserts_multiple_rows(self, dao: EvalDAO) -> None:
        """Two different EvalResult objects for the same convo_id insert two rows.

        FINDING-1 fix: UNIQUE(convo_id, judge_model) was removed because
        judge_model is always "" for Blockbrain evaluations.  With that
        constraint present, every save() for the same conversation beyond the
        first silently deleted the previous row (data loss on multi-turn convos).

        Idempotency is now UUID-only: re-saving the *same* Python object is a
        no-op; saving two distinct EvalResult objects correctly persists both.
        """
        r1 = _make_result(convo_id="c1", judge_model="gpt-4o", score=0.7)
        r2 = _make_result(convo_id="c1", judge_model="gpt-4o", score=0.9)
        dao.save(r1, _make_input())
        dao.save(r2, _make_input())

        rows = dao.connection.execute(
            "SELECT COUNT(*) as cnt FROM eval_results WHERE convo_id = 'c1'"
        ).fetchone()
        # Two distinct UUIDs → two rows (multi-turn preserved)
        assert rows["cnt"] == 2

    def test_get_by_convo_id_returns_both_rows(self, dao: EvalDAO) -> None:
        """FINDING-1 fix: get_by_convo_id must return 2 rows for a 2-turn convo.

        With the old UNIQUE(convo_id, judge_model) constraint and judge_model=""
        for every row, the second INSERT OR REPLACE would silently delete the
        first row, causing get_by_convo_id to return only 1 result.

        Red phase: pre-fix code returned len==1 for this setup.
        Green phase: without the UNIQUE constraint, both rows persist.
        """
        # Both turns for the same convo with the same (empty) judge_model,
        # exactly as Blockbrain returns — judge_model is always "".
        r1 = _make_result(convo_id="multi-turn", judge_model="", score=0.7)
        r2 = _make_result(convo_id="multi-turn", judge_model="", score=0.9)
        dao.save(r1, _make_input(prompt="Q1", output="A1"))
        dao.save(r2, _make_input(prompt="Q2", output="A2"))

        results = dao.get_by_convo_id("multi-turn")
        assert len(results) == 2, (
            f"Expected 2 rows for multi-turn convo, got {len(results)}. "
            "This indicates UNIQUE(convo_id, judge_model) is still present."
        )


class TestIsolationLevelAndTransactions:
    """FINDING-4 fix: isolation_level='' provides real WITH conn: transaction semantics.

    Pre-fix: isolation_level=None (autocommit). The 'with conn:' context manager
    did NOT provide rollback — every statement committed immediately, so a partial
    migration failure left an inconsistent schema permanently.

    Post-fix: isolation_level='' (deferred transactions). 'with conn:' provides
    real COMMIT/ROLLBACK. A failed block rolls back all statements in the block.

    Red phase:
    - test_isolation_level_is_deferred: assertion ``== ""`` fails with None (pre-fix).
    - test_failed_migration_block_rolls_back: with isolation_level=None, the
      INSERT inside the failed with-block commits immediately, leaving version=99.
    """

    def test_isolation_level_is_deferred_transaction(self, dao: EvalDAO) -> None:
        """isolation_level must be '' (deferred), NOT None (autocommit).

        FINDING-4 fix: None activates autocommit — 'with conn:' provides no rollback.
        '' activates Python's default deferred transaction mode.
        """
        assert dao.connection.isolation_level == "", (
            f"Expected isolation_level='' (deferred), got {dao.connection.isolation_level!r}. "
            "isolation_level=None means autocommit — 'with conn:' has no rollback semantics."
        )

    def test_failed_migration_block_rolls_back(self, dao: EvalDAO) -> None:
        """A failed 'with conn:' block must roll back all statements inside it.

        FINDING-4 fix: with isolation_level=None (pre-fix), each statement in the
        block committed immediately. A failure mid-block left partial state in the DB.
        With isolation_level='' (post-fix), the entire block is atomic — failure
        rolls back all statements.

        We simulate this by attempting to INSERT a fake schema version inside a
        'with conn:' block that fails, then verify the INSERT was rolled back.
        """
        conn = dao.connection

        try:
            with conn:
                conn.execute(
                    "INSERT OR REPLACE INTO schema_version (version) VALUES (?)", (999,)
                )
                raise RuntimeError("simulated mid-block failure")
        except RuntimeError:
            pass  # expected

        row = conn.execute(
            "SELECT MAX(version) as v FROM schema_version"
        ).fetchone()
        # v0.3 schema is at version 4; assert version 999 was rolled back
        assert row["v"] != 999, (
            f"Expected version=4 after rollback (not 999), got {row['v']}. "
            "This means 'with conn:' did NOT roll back — isolation_level is likely None."
        )
        assert row["v"] == 4, (
            f"Expected current schema version=4, got {row['v']}."
        )


class TestNullHallucinationRisk:
    """FINDING-6 fix: get_by_id on a row with accuracy set but hallucination_risk=NULL
    must not raise ValueError.

    Pre-fix: _row_to_result guarded only on ``row['accuracy'] is not None`` before
    constructing EvalDimensions. When hallucination_risk=NULL, ``HallucinationRisk(None)``
    raised ``ValueError`` — an unhandled exception not in the library's LLMEvalError hierarchy.

    Post-fix: guard is ``accuracy is not None AND hallucination_risk is not None``.
    When hallucination_risk is NULL, dimensions is set to None (the null path).

    Red phase:
    - Pre-fix: get_by_id raises ValueError (not LLMEvalError) for this row → test fails.
    - Post-fix: get_by_id returns an EvalResult with dimensions=None → test passes.
    """

    def test_get_by_id_null_hallucination_risk_returns_none_dimensions(
        self, dao: EvalDAO
    ) -> None:
        """Row with accuracy=0.5 and hallucination_risk=NULL must parse without error."""
        result_id = str(uuid.uuid4())
        # Bypass the normal save() path to insert the inconsistent state
        # (accuracy set, hallucination_risk NULL — possible via external DB manipulation
        # or a future migration that adds the accuracy column before hallucination_risk)
        dao.connection.execute(
            """
            INSERT INTO eval_results (
                id, mode, score, passed, accuracy, consistency, task_success,
                hallucination_risk, reasoning, cost_usd, model, judge_model,
                timestamp, threshold, eval_input_prompt, eval_input_output
            ) VALUES (
                ?, 'judge', 0.5, 0, 0.5, 0.5, 0.5, NULL,
                'test', 0.0, 'gpt-4o', '', ?, 0.7, 'prompt', 'output'
            )
            """,
            (result_id, _utc_now_iso()),
        )
        dao.connection.commit()

        # Must not raise ValueError
        result = dao.get_by_id(result_id)
        assert result is not None
        assert result.dimensions is None, (
            "Expected dimensions=None when hallucination_risk is NULL, "
            f"got {result.dimensions!r}. Pre-fix code would raise ValueError here."
        )
        assert result.score == 0.5

    def test_get_by_id_corrupt_hallucination_risk_raises_llm_eval_error(
        self, dao: EvalDAO
    ) -> None:
        """A row with an invalid (non-null) hallucination_risk raises LLMEvalError, not ValueError.

        FINDING-6 fix also adds a try/except ValueError → LLMEvalError re-raise
        inside the hallucination_risk construction path.

        The CHECK constraint normally prevents inserting invalid values, so this
        tests the defense-in-depth path for rows from externally-modified DBs.
        We skip this test if the CHECK constraint rejects the INSERT.
        """
        from llm_eval.exceptions import LLMEvalError
        import sqlite3 as _sqlite3

        result_id = str(uuid.uuid4())
        # Attempt to insert a row with an invalid hallucination_risk value.
        # SQLite's CHECK constraint will reject this — if it does, skip.
        try:
            dao.connection.execute(
                """
                INSERT INTO eval_results (
                    id, mode, score, passed, accuracy, consistency, task_success,
                    hallucination_risk, reasoning, cost_usd, model, judge_model,
                    timestamp, threshold, eval_input_prompt, eval_input_output
                ) VALUES (
                    ?, 'judge', 0.5, 0, 0.5, 0.5, 0.5, 'CORRUPT_VALUE',
                    'test', 0.0, 'gpt-4o', '', ?, 0.7, 'prompt', 'output'
                )
                """,
                (result_id, _utc_now_iso()),
            )
            dao.connection.commit()
        except _sqlite3.IntegrityError:
            # CHECK constraint enforced — this is the expected path in production.
            # The LLMEvalError defense-in-depth is unreachable via normal INSERT.
            pytest.skip(
                "CHECK constraint prevented corrupt hallucination_risk insert — "
                "defense-in-depth path not reachable via SQLite's own enforcement."
            )

        with pytest.raises(LLMEvalError):
            dao.get_by_id(result_id)


# ---------------------------------------------------------------------------
# V0.2-F2 — v0→v3 migration does not crash on golden_dataset_id index
# ---------------------------------------------------------------------------


def test_v0_to_v3_migration_does_not_crash_on_golden_index() -> None:
    """V0.2-F2: Legacy v0-era DB (no golden_dataset_id column, no schema_version table)
    can migrate to v3 without OperationalError.

    The bug: _DDL_INDEXES (shared list) contained idx_eval_results_golden_dataset_id.
    When the legacy v0→v2 path ran, it applied that index before ALTER TABLE added the
    column — causing OperationalError: no such column: golden_dataset_id.

    Fix: split into _DDL_INDEXES_BASE (5 legacy indexes) and _DDL_INDEXES_V3 (1 v3 index).
    Legacy path uses BASE only; v2→v3 and fresh install use BASE + V3.
    """
    import os
    import sqlite3 as _sqlite3
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        # Create a pre-v2 DB: has eval_results but NO schema_version table,
        # NO golden_dataset_id column. This simulates a v0-era database.
        conn = _sqlite3.connect(db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        # Create eval_results WITHOUT schema_version table (pre-v2 shape)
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
        # Deliberately do NOT create schema_version — simulates pre-v1 state
        conn.commit()
        conn.close()

        # Instantiating EvalDAO must not raise OperationalError
        # (the prior bug: idx_eval_results_golden_dataset_id would fail with
        # "no such column: golden_dataset_id" on this DB shape)
        dao = EvalDAO(db_path=db_path)

        # Verify migration completed to at least v3 (v0.3 bumps to v4)
        version_row = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        assert version_row is not None
        assert version_row["version"] >= 3

        # Verify golden_dataset_id column now exists
        columns = dao.connection.execute(
            "PRAGMA table_info(eval_results)"
        ).fetchall()
        col_names = [c["name"] for c in columns]
        assert "golden_dataset_id" in col_names

        dao.close()
    finally:
        try:
            os.unlink(db_path)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# V0.2-F3 — golden_dataset_id persisted and retrievable via dao.get_by_id
# ---------------------------------------------------------------------------


class TestGoldenDatasetIdPersistence:
    """V0.2-F3: golden_dataset_id on EvalResult is saved and loaded through the DAO.

    The fix adds EvalInput.golden_dataset_id, threads it through runner.run_eval to
    EvalResult.golden_dataset_id, and persists it in eval_results. This test verifies
    the persistence layer correctly stores and reads back the FK column — independent
    of mocking.
    """

    def test_get_by_id_returns_golden_dataset_id(self, dao: EvalDAO) -> None:
        """EvalResult saved with golden_dataset_id persists and reads back same value.

        V0.2-F3 (b): dao.get_by_id(result.id).golden_dataset_id must equal the dataset
        id that was saved. The FK requires a corresponding golden_datasets row to exist
        first — we create one via save_golden_dataset before saving the eval_result.
        """
        from llm_eval.persistence import _utc_now_iso
        from llm_eval.types import GoldenCase

        # First create the referenced golden dataset (FK requires row to exist)
        cases = [GoldenCase(input="Q", expected_output="A")]
        dataset_id = dao.save_golden_dataset(name="round-trip-dataset", cases=cases)

        result = EvalResult(
            mode=EvalMode.JUDGE,
            score=0.9,
            passed=True,
            reasoning="test",
            model="gpt-4o",
            judge_model="",
            timestamp=_utc_now_iso(),
            threshold=0.7,
            eval_input_prompt="Q",
            golden_dataset_id=dataset_id,
        )
        eval_input = _make_input()
        dao.save(result, eval_input)

        fetched = dao.get_by_id(result.id)
        assert fetched is not None
        assert fetched.golden_dataset_id == dataset_id, (
            f"Expected golden_dataset_id={dataset_id!r}, got {fetched.golden_dataset_id!r}"
        )

    def test_get_by_id_returns_none_golden_dataset_id_when_not_set(
        self, dao: EvalDAO
    ) -> None:
        """EvalResult saved without golden_dataset_id reads back None."""
        from llm_eval.persistence import _utc_now_iso

        result = EvalResult(
            mode=EvalMode.JUDGE,
            score=0.8,
            passed=True,
            reasoning="test",
            model="gpt-4o",
            judge_model="",
            timestamp=_utc_now_iso(),
            threshold=0.7,
            eval_input_prompt="Q",
            golden_dataset_id=None,
        )
        eval_input = _make_input()
        dao.save(result, eval_input)

        fetched = dao.get_by_id(result.id)
        assert fetched is not None
        assert fetched.golden_dataset_id is None, (
            f"Expected golden_dataset_id=None, got {fetched.golden_dataset_id!r}"
        )


# ---------------------------------------------------------------------------
# Phase 8 — schema v4 + optimization_runs DAO
# ---------------------------------------------------------------------------


class TestSchemaV4Migration:
    """Tests for the v3→v4 migration adding optimization_runs table."""

    def test_migration_v3_to_v4_adds_optimization_runs_table(
        self, tmp_path
    ) -> None:
        """A v3 database gets optimization_runs table on EvalDAO construction."""
        import sqlite3

        path = str(tmp_path / "v3.db")
        conn = sqlite3.connect(path)
        conn.executescript("""
            CREATE TABLE schema_version (version INTEGER PRIMARY KEY);
            INSERT INTO schema_version VALUES (3);
            CREATE TABLE eval_results (id TEXT PRIMARY KEY);
            CREATE TABLE golden_datasets (id TEXT PRIMARY KEY);
        """)
        conn.commit()
        conn.close()

        dao = EvalDAO(path)  # triggers migration
        row = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        assert row[0] == 4

        cols = {
            r[1]
            for r in dao.connection.execute(
                "PRAGMA table_info(optimization_runs)"
            ).fetchall()
        }
        expected = {
            "id", "created_at", "mode", "baseline_text", "baseline_score",
            "baseline_cost", "best_text", "best_score", "best_cost",
            "threshold", "iterations", "history_json", "reason_for_stop",
            "config_json", "total_cb_spent",
        }
        assert expected <= cols

    def test_v3_to_v4_migration_preserves_existing_eval_results(
        self, tmp_path
    ) -> None:
        """SECONDARY-FIX 4: eval_results rows survive the v3→v4 migration intact.

        Pattern from test_v2_to_v3_upgrade_preserves_eval_results (lessons.md):
        INSERT one representative row BEFORE migration, open with EvalDAO (triggers
        migration), assert the row is still retrievable afterward. Also assert
        schema_version shows version=4.
        """
        import sqlite3

        path = str(tmp_path / "v3_data.db")
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row

        # Build a v3 schema by hand (no optimization_runs table yet)
        conn.executescript("""
            CREATE TABLE schema_version (version INTEGER PRIMARY KEY);
            INSERT INTO schema_version VALUES (3);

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
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                golden_dataset_id TEXT
            );

            CREATE TABLE golden_datasets (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                cases_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)

        # INSERT one eval_results row before migration
        test_id = "pre-migration-row-abc123"
        conn.execute(
            """
            INSERT INTO eval_results
                (id, mode, score, passed, reasoning, cost_usd, model, judge_model,
                 timestamp, convo_id, threshold, eval_input_prompt, eval_input_output)
            VALUES
                (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                test_id, "judge", 0.85, 1, "looks good", 0.001, "gpt-4o", "",
                "2026-05-24T10:00:00.000000Z", "convo-preserve-test", 0.7,
                "What is 2+2?", "4",
            ),
        )
        conn.commit()
        conn.close()

        # Trigger migration by opening EvalDAO
        dao = EvalDAO(path)

        # Assert schema_version is now 4
        version_row = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        assert version_row[0] == 4, f"Expected schema_version=4, got {version_row[0]}"

        # Assert the pre-migration row is still present and intact
        fetched = dao.get_by_id(test_id)
        assert fetched is not None, (
            f"Pre-migration eval_results row {test_id!r} was lost during v3→v4 migration"
        )
        assert fetched.model == "gpt-4o"
        assert fetched.score == pytest.approx(0.85)
        assert fetched.convo_id == "convo-preserve-test"

        dao.close()


def _make_test_run(
    dao: EvalDAO, run_id: str = "run-1", mode: str = "prompt"
) -> None:
    """SECONDARY-FIX 7: Module-level helper (was TestOptimizationRunDAO._save which
    did not use self). Saves a canonical test OptimizationRun row for reuse across
    TestOptimizationRunDAO tests.
    """
    import json
    dao.save_optimization_run(
        run_id=run_id,
        mode=mode,
        baseline_text="original prompt",
        baseline_score=0.88,
        baseline_cost=180,
        best_text="shorter prompt",
        best_score=0.84,
        best_cost=80,
        threshold=0.7,
        iterations=3,
        history_json=json.dumps([{"iter": 1}]),
        reason_for_stop="converged",
        config_json="{}",
        total_cb_spent=540,
    )


class TestOptimizationRunDAO:
    """Tests for save_optimization_run / get_optimization_run / list_optimization_runs."""

    @pytest.fixture()
    def dao(self, tmp_path: "pathlib.Path") -> EvalDAO:
        import pathlib
        return EvalDAO(str(tmp_path / "fresh.db"))

    def test_save_and_get_round_trip(self, dao: EvalDAO) -> None:
        """save + get returns the correct stored values."""
        _make_test_run(dao, run_id="run-1")
        got = dao.get_optimization_run("run-1")
        assert got is not None
        assert got["best_text"] == "shorter prompt"
        assert got["best_cost"] == 80
        assert got["mode"] == "prompt"
        assert got["total_cb_spent"] == 540

    def test_insert_or_ignore_first_save_wins(self, dao: EvalDAO) -> None:
        """DB HIGH-3: second save with same run_id is ignored (first save wins)."""
        import json

        _make_test_run(dao, run_id="run-dup")
        # Attempt to overwrite with different data
        dao.save_optimization_run(
            run_id="run-dup",
            mode="tool_desc",
            baseline_text="OVERWRITE",
            baseline_score=0.99,
            baseline_cost=1,
            best_text="OVERWRITE",
            best_score=0.99,
            best_cost=1,
            threshold=0.5,
            iterations=99,
            history_json=json.dumps([]),
            reason_for_stop="max_iter",
            config_json="{}",
            total_cb_spent=1,
        )
        got = dao.get_optimization_run("run-dup")
        assert got is not None
        # Must still have original data
        assert got["best_text"] == "shorter prompt"
        assert got["mode"] == "prompt"

    def test_list_returns_summary_only(self, dao: EvalDAO) -> None:
        """DB MEDIUM-4: list_optimization_runs does NOT include history_json or baseline_text."""
        _make_test_run(dao, run_id="run-list-1")
        rows = dao.list_optimization_runs()
        assert len(rows) == 1
        row = rows[0]
        assert "history_json" not in row
        assert "baseline_text" not in row
        assert "best_text" not in row
        assert "id" in row
        assert "mode" in row
        assert "total_cb_spent" in row

    def test_list_filtered_by_mode(self, dao: EvalDAO) -> None:
        """list_optimization_runs(mode=...) filters correctly."""
        _make_test_run(dao, run_id="run-p1", mode="prompt")
        _make_test_run(dao, run_id="run-t1", mode="tool_desc")
        prompts = dao.list_optimization_runs(mode="prompt")
        tools = dao.list_optimization_runs(mode="tool_desc")
        assert len(prompts) == 1 and prompts[0]["id"] == "run-p1"
        assert len(tools) == 1 and tools[0]["id"] == "run-t1"

    def test_optional_created_at_stored(self, dao: EvalDAO) -> None:
        """DB MEDIUM-7: optional created_at param is stored correctly."""
        import json

        custom_ts = "2026-05-24T10:00:00.000000Z"
        dao.save_optimization_run(
            run_id="run-ts",
            mode="prompt",
            baseline_text="x",
            baseline_score=0.8,
            baseline_cost=10,
            best_text="y",
            best_score=0.8,
            best_cost=8,
            threshold=0.7,
            iterations=1,
            history_json=json.dumps([]),
            reason_for_stop="max_iter",
            config_json="{}",
            total_cb_spent=18,
            created_at=custom_ts,
        )
        got = dao.get_optimization_run("run-ts")
        assert got is not None
        assert got["created_at"] == custom_ts


# ---------------------------------------------------------------------------
# GAP-FIX 3 — DB CHECK-constraint behavioral tests
# ---------------------------------------------------------------------------


class TestCheckConstraintsBehavioral:
    """GAP-FIX 3: CHECK constraints must reject invalid values with IntegrityError.

    The constraints are in the DDL but previously had no test that attempted
    an invalid INSERT and asserted sqlite3.IntegrityError. This class provides
    that behavioral coverage.
    """

    @pytest.fixture()
    def dao(self, tmp_path) -> EvalDAO:
        return EvalDAO(str(tmp_path / "check_constraints.db"))

    def _base_insert_kwargs(self) -> dict:
        """Return a valid set of keyword args for save_optimization_run."""
        import json
        return dict(
            mode="prompt",
            baseline_text="original",
            baseline_score=0.9,
            baseline_cost=200,
            best_text="shorter",
            best_score=0.85,
            best_cost=100,
            threshold=0.7,
            iterations=2,
            history_json=json.dumps([]),
            reason_for_stop="converged",
            config_json="{}",
            total_cb_spent=400,
        )

    def test_optimization_runs_mode_check_rejects_invalid(self, dao: EvalDAO) -> None:
        """GAP-FIX 3a: CHECK(mode IN ('prompt','tool_desc')) rejects 'invalid_mode' with IntegrityError.

        Note: save_optimization_run() uses INSERT OR IGNORE which silences CHECK violations.
        The test therefore inserts via raw SQL (plain INSERT, no conflict resolution).
        """
        import sqlite3

        with pytest.raises(sqlite3.IntegrityError) as exc_info:
            dao.connection.execute(
                """
                INSERT INTO optimization_runs
                    (id, created_at, mode,
                     baseline_text, baseline_score, baseline_cost,
                     best_text, best_score, best_cost,
                     threshold, iterations,
                     history_json, reason_for_stop, config_json, total_cb_spent)
                VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "chk-mode-raw",
                    "2026-05-24T10:00:00.000000Z",
                    "invalid_mode",          # violates CHECK(mode IN ...)
                    "orig", 0.9, 100,
                    "best", 0.85, 80,
                    0.7, 1, "[]", "converged", "{}", 200,
                ),
            )
            dao.connection.commit()

        # The error message must mention the CHECK constraint.
        error_msg = str(exc_info.value).upper()
        assert "CHECK" in error_msg or "CONSTRAINT" in error_msg, (
            f"Expected CHECK constraint error, got: {exc_info.value}"
        )

    def test_optimization_runs_created_at_check_rejects_malformed(self, dao: EvalDAO) -> None:
        """GAP-FIX 3b: CHECK(created_at GLOB '????-??-??T*') rejects 'not-a-timestamp' with IntegrityError."""
        import sqlite3

        # Bypass save_optimization_run (which auto-generates created_at) and
        # use raw SQL to inject an invalid created_at value directly.
        with pytest.raises(sqlite3.IntegrityError) as exc_info:
            dao.connection.execute(
                """
                INSERT INTO optimization_runs
                    (id, created_at, mode, baseline_text, baseline_score, baseline_cost,
                     best_text, best_score, best_cost, threshold, iterations,
                     history_json, reason_for_stop, config_json, total_cb_spent)
                VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "chk-ts",
                    "not-a-timestamp",   # invalid created_at
                    "prompt",
                    "orig",
                    0.9,
                    100,
                    "best",
                    0.85,
                    80,
                    0.7,
                    1,
                    "[]",
                    "converged",
                    "{}",
                    200,
                ),
            )
            dao.connection.commit()

        error_msg = str(exc_info.value).upper()
        assert "CHECK" in error_msg or "CONSTRAINT" in error_msg, (
            f"Expected CHECK constraint error, got: {exc_info.value}"
        )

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

    def test_schema_version_is_3(self, dao: EvalDAO) -> None:
        """V0.2: schema version bumped to 3 after adding golden_datasets table."""
        row = dao.connection.execute(
            "SELECT version FROM schema_version"
        ).fetchone()
        assert row["version"] == 3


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
        assert row["v"] == 3, (
            f"Expected version=3 after rollback, got {row['v']}. "
            "This means 'with conn:' did NOT roll back — isolation_level is likely None."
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

        # Verify migration completed to v3
        version_row = dao.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        assert version_row is not None
        assert version_row["version"] == 3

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

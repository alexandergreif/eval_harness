"""
SQLite Data Access Object for EvalResult persistence.

Security hardening applied:
  - SEC-F7: os.chmod(db_path, 0o600) after DB creation
  - DB-F2: ISO-8601 UTC-only timestamps enforced by CHECK constraint + Python UTC formatting
  - DB-F3: composite (model, passed) index replaces standalone idx_passed
  - DB-F4: schema_version table + _run_migrations() — current version = 3
  - DB-F5: single shared connection, check_same_thread=False, WAL + foreign_keys pragmas

V0.2 schema additions (version 3):
  - golden_datasets table: id, name (UNIQUE NOT NULL BINARY), cases_json
    (CHECK json_valid), created_at
  - eval_results.golden_dataset_id: nullable FK REFERENCES golden_datasets(id)
    ON DELETE SET NULL
  - DBv2-F1: after ALTER TABLE, PRAGMA foreign_key_list assertion
  - DBv2-F3: fresh installs embed golden_dataset_id in _DDL_EVAL_RESULTS
  - DBv2-F4: golden_datasets.name UNIQUE NOT NULL (BINARY, case-sensitive).
    DAO methods call name.strip() before INSERT/SELECT. Empty → ConfigurationError.
  - DBv2-F5: CHECK(json_valid(cases_json)) in golden_datasets DDL
  - DBv2-F7: idx_eval_results_golden_dataset_id in both fresh and upgrade paths
  - DBv2-F8: save_golden_dataset() raises DuplicateDatasetNameError on IntegrityError
  - DBv2-F9: get_golden_dataset(id) and get_golden_dataset_by_name(name) — two methods
  - DBv2-F10: list_golden_datasets() uses SQL json_array_length for case_count

Thread safety: EvalDAO is NOT thread-safe. Use from a single thread only.
For batch writes, wrap the loop in ``with dao.connection:`` (auto-commit context).
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from llm_eval.exceptions import ConfigurationError, DuplicateDatasetNameError
from llm_eval.types import EvalDimensions, EvalInput, EvalMode, EvalResult, GoldenCase, HallucinationRisk, TokenUsage

# ---------------------------------------------------------------------------
# Schema DDL
# ---------------------------------------------------------------------------

_SCHEMA_CURRENT_VERSION = 4

# DBv2-F3: Fresh-install DDL includes golden_dataset_id directly so fresh installs
# and the constant don't drift. This is the canonical column definition.
_DDL_EVAL_RESULTS = """
CREATE TABLE IF NOT EXISTS eval_results (
    id                  TEXT PRIMARY KEY,
    mode                TEXT NOT NULL CHECK(mode IN ('judge', 'golden')),
    score               REAL NOT NULL CHECK(score >= 0.0 AND score <= 1.0),
    passed              INTEGER NOT NULL CHECK(passed IN (0, 1)),
    accuracy            REAL,
    consistency         REAL,
    task_success        REAL,
    hallucination_risk  TEXT CHECK(hallucination_risk IN ('low', 'medium', 'high')),
    reasoning           TEXT NOT NULL DEFAULT '',
    prompt_tokens       INTEGER,
    completion_tokens   INTEGER,
    total_tokens        INTEGER,
    cost_usd            REAL NOT NULL DEFAULT 0.0,
    model               TEXT NOT NULL,
    judge_model         TEXT NOT NULL DEFAULT '',
    timestamp           TEXT NOT NULL CHECK(timestamp GLOB '????-??-??T??:??:??*'),
    convo_id            TEXT,
    threshold           REAL NOT NULL DEFAULT 0.7,
    eval_input_prompt   TEXT NOT NULL DEFAULT '',
    eval_input_output   TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    golden_dataset_id   TEXT REFERENCES golden_datasets(id) ON DELETE SET NULL
);
"""

# DBv2-F5: CHECK(json_valid(cases_json)) guards against corrupt JSON at DB layer.
# DBv2-F4: name UNIQUE NOT NULL — BINARY (case-sensitive) collation in SQLite default.
_DDL_GOLDEN_DATASETS = """
CREATE TABLE IF NOT EXISTS golden_datasets (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    cases_json  TEXT NOT NULL CHECK(json_valid(cases_json)),
    created_at  TEXT NOT NULL CHECK(created_at GLOB '????-??-??T??:??:??*')
);
"""

_DDL_SCHEMA_VERSION = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);
"""

# V0.2-F2: Split into BASE (v1/v2 indexes, no reference to v3 columns) and V3
# (indexes that reference columns added in the v3 migration).
# The legacy v0→v2 path MUST only use _DDL_INDEXES_BASE because golden_dataset_id
# does not exist yet when that path runs.
_DDL_INDEXES_BASE = [
    "CREATE INDEX IF NOT EXISTS idx_eval_results_convo_id ON eval_results(convo_id);",
    "CREATE INDEX IF NOT EXISTS idx_eval_results_model ON eval_results(model);",
    "CREATE INDEX IF NOT EXISTS idx_eval_results_timestamp ON eval_results(timestamp);",
    # DB-F3: composite (model, passed) replaces standalone idx_passed
    "CREATE INDEX IF NOT EXISTS idx_eval_results_model_passed ON eval_results(model, passed);",
    "CREATE INDEX IF NOT EXISTS idx_eval_results_model_timestamp ON eval_results(model, timestamp);",
]

# DBv2-F7: index on golden_dataset_id — only applicable once that column exists (v3+)
_DDL_INDEXES_V3 = [
    "CREATE INDEX IF NOT EXISTS idx_eval_results_golden_dataset_id ON eval_results(golden_dataset_id);",
]

# v0.3 — optimization_runs table (schema v4)
# DB HIGH-2: CHECK constraints on created_at (ISO-8601 format) and mode.
_DDL_OPTIMIZATION_RUNS = """
CREATE TABLE IF NOT EXISTS optimization_runs (
    id              TEXT    PRIMARY KEY,
    created_at      TEXT    NOT NULL
                            CHECK(created_at GLOB '????-??-??T??:??:??*'),
    mode            TEXT    NOT NULL
                            CHECK(mode IN ('prompt', 'tool_desc')),
    baseline_text   TEXT    NOT NULL,
    baseline_score  REAL    NOT NULL,
    baseline_cost   INTEGER NOT NULL,
    best_text       TEXT    NOT NULL,
    best_score      REAL    NOT NULL,
    best_cost       INTEGER NOT NULL,
    threshold       REAL    NOT NULL,
    iterations      INTEGER NOT NULL,
    history_json    TEXT    NOT NULL,
    reason_for_stop TEXT    NOT NULL,
    config_json     TEXT    NOT NULL,
    total_cb_spent  INTEGER NOT NULL
);
"""

# DB MEDIUM-5: composite index replaces low-cardinality mode-only index.
# This supports both "list by mode" and "sort by date" in a single scan.
_DDL_INDEXES_V4 = [
    "CREATE INDEX IF NOT EXISTS idx_opt_runs_mode_created_at "
    "ON optimization_runs(mode, created_at DESC);",
]


def _utc_now_iso() -> str:
    """Return current UTC time as naive ISO-8601 string (no timezone suffix).

    DB-F2: All timestamps stored in this format. Never mix with tz-aware strings.
    Format: 2026-05-23T14:30:00.123456Z — lexicographic sort is correct for SQLite.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


# ---------------------------------------------------------------------------
# EvalDAO
# ---------------------------------------------------------------------------


class EvalDAO:
    """SQLite Data Access Object for EvalResult persistence.

    Not thread-safe. Use from a single thread.
    For batch inserts, wrap in ``with dao.connection:`` for a single transaction.

    Idempotency is by UUID (result.id) only.
    Calling save() with the same Python EvalResult object (same UUID) is a
    no-op (REPLACE on primary key overwrites with identical data).
    Calling save() with two different EvalResult objects (different UUIDs) for
    the same conversation turn inserts two independent rows — which is the
    correct behavior for multi-turn conversations where judge_model is always "".

    Golden datasets (V0.2):
    - golden_datasets.name is UNIQUE NOT NULL and BINARY (case-sensitive) in SQLite.
    - All DAO methods call name.strip() before INSERT/SELECT. Empty name after
      strip raises ConfigurationError.
    """

    def __init__(self, db_path: str = "evals.db") -> None:
        """Open/create DB, set permissions, run schema migration."""
        self._db_path = db_path
        self.connection = sqlite3.connect(
            db_path,
            check_same_thread=False,   # single-writer; document non-thread-safety
            isolation_level="",        # deferred transactions; ``with conn:`` provides
                                       # real COMMIT/ROLLBACK semantics (not autocommit)
        )
        self.connection.row_factory = sqlite3.Row

        # DB-F5: configure pragmas
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.execute("PRAGMA synchronous=NORMAL")
        self.connection.execute("PRAGMA busy_timeout=5000")

        # DB-F4: run migrations
        self._run_migrations()

        # SEC-F7: set file permissions to 0600 (owner read/write only)
        # Skip for in-memory databases
        if db_path != ":memory:":
            try:
                os.chmod(db_path, 0o600)
            except OSError:
                pass  # Best-effort; e.g. on Windows or read-only mounts

    def _run_migrations(self) -> None:
        """Create tables and run pending schema migrations.

        DBv2-F3: Two distinct paths:
          - Fresh install (no eval_results table yet): create golden_datasets
            first (so FK in eval_results DDL resolves), then eval_results (with
            golden_dataset_id already included), then indexes. Set version=3.
          - v2 upgrade: CREATE golden_datasets + ALTER TABLE eval_results ADD COLUMN
            + FK-assertion + CREATE INDEX + set version=3.

        Version history:
          v1: initial schema (had UNIQUE(convo_id, judge_model) constraint)
          v2: removed UNIQUE(convo_id, judge_model) to allow multi-turn conversations
          v3: added golden_datasets table + eval_results.golden_dataset_id FK column

        NOTE on SQLite DDL + transactions:
        ALTER TABLE is a DDL statement that in SQLite causes an implicit commit when
        Python's sqlite3 connection is in deferred-transaction mode (isolation_level='').
        To avoid interference with the ``with conn:`` transaction manager, DDL-heavy
        migration steps use explicit ``conn.execute('BEGIN')`` / ``conn.commit()`` /
        ``conn.rollback()`` instead of ``with conn:``. DML-only steps (INSERT schema_version)
        may use ``with conn:`` safely.
        """
        # Always create schema_version first (DDL — auto-committed by SQLite DDL rules)
        self.connection.execute(_DDL_SCHEMA_VERSION)
        self.connection.commit()

        # Check if eval_results exists (distinguishes fresh vs upgrade)
        table_row = self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='eval_results'"
        ).fetchone()
        has_eval_results = table_row is not None

        # Read current version
        row = self.connection.execute(
            "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
        ).fetchone()
        current_version = row["version"] if row else None

        if not has_eval_results:
            # --- FRESH INSTALL PATH ---
            # DBv2-F3: create golden_datasets FIRST so the FK in _DDL_EVAL_RESULTS resolves
            self.connection.execute(_DDL_GOLDEN_DATASETS)
            self.connection.execute(_DDL_EVAL_RESULTS)
            # v0.3: create optimization_runs table for fresh installs
            self.connection.execute(_DDL_OPTIMIZATION_RUNS)
            # V0.2-F2: Fresh install gets BASE + V3 + V4 indexes
            for idx_ddl in _DDL_INDEXES_BASE + _DDL_INDEXES_V3 + _DDL_INDEXES_V4:
                self.connection.execute(idx_ddl)
            self.connection.execute(
                "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
                (_SCHEMA_CURRENT_VERSION,),
            )
            self.connection.commit()
            return  # Fresh install complete

        if current_version is None or current_version < 2:
            # --- v0→v1→v2 UPGRADE PATH (legacy; should not occur in production) ---
            # V0.2-F2: Only BASE indexes here — golden_dataset_id column does NOT exist yet.
            # Never include _DDL_INDEXES_V3 in this path.
            self.connection.execute(_DDL_GOLDEN_DATASETS)
            for idx_ddl in _DDL_INDEXES_BASE:
                self.connection.execute(idx_ddl)
            self.connection.execute(
                "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
                (2,),
            )
            self.connection.commit()
            current_version = 2

        if current_version == 2:
            # --- v2→v3 UPGRADE PATH ---
            # Create golden_datasets table (DDL; implicitly committed by SQLite)
            self.connection.execute(_DDL_GOLDEN_DATASETS)

            # Add golden_dataset_id column to eval_results
            # ALTER TABLE is DDL — implicitly committed by SQLite
            self.connection.execute(
                "ALTER TABLE eval_results ADD COLUMN golden_dataset_id TEXT "
                "REFERENCES golden_datasets(id) ON DELETE SET NULL"
            )

            # DBv2-F1: Assert FK was registered. SQLite < 3.35 may not register
            # FK clauses added via ALTER TABLE. CPython 3.11+ ships SQLite 3.39+.
            fk_list = self.connection.execute(
                "PRAGMA foreign_key_list('eval_results')"
            ).fetchall()
            fk_names = [r["table"] for r in fk_list]
            if "golden_datasets" not in fk_names:
                raise RuntimeError(
                    "FK registration failed — SQLite < 3.35 incompat: "
                    "golden_dataset_id REFERENCES golden_datasets was not registered."
                )

            # DBv2-F7: Add index on golden_dataset_id (DDL — implicitly committed)
            self.connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_eval_results_golden_dataset_id "
                "ON eval_results(golden_dataset_id)"
            )

            # Update schema version (DML — must be committed explicitly)
            self.connection.execute(
                "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
                (3,),
            )
            self.connection.commit()
            current_version = 3

        if current_version == 3:
            # --- v3→v4 UPGRADE PATH ---
            # DB HIGH-1: IMPORTANT — do NOT wrap the schema_version INSERT in
            # ``with self.connection:``. DDL statements (CREATE TABLE, CREATE INDEX)
            # cause an implicit SQLite commit which de-syncs the ``with conn:``
            # context manager. Always commit DML explicitly after DDL.

            # Create optimization_runs table (DDL — implicitly committed by SQLite)
            self.connection.execute(_DDL_OPTIMIZATION_RUNS)

            # Create v4-specific indexes (DDL — implicitly committed by SQLite)
            for ddl in _DDL_INDEXES_V4:
                self.connection.execute(ddl)

            # Update schema_version (DML — commit explicitly; NOT inside with conn:)
            self.connection.execute(
                "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
                (4,),
            )
            self.connection.commit()

        # v4 fresh-install path is handled by the fresh-install block above
        # (it uses _SCHEMA_CURRENT_VERSION=4, so fresh installs jump directly to v4)

    # ---------------------------------------------------------------------------
    # Write — EvalResult
    # ---------------------------------------------------------------------------

    def save(self, result: EvalResult, eval_input: EvalInput) -> None:
        """Insert or replace an EvalResult row.

        Idempotency is by UUID (result.id) only.
        Re-saving the same Python EvalResult object (same UUID) is a no-op —
        the REPLACE fires on the PRIMARY KEY and overwrites with identical data.

        Calling save() twice with two *different* EvalResult objects
        (different UUIDs, even for the same conversation turn) inserts two
        independent rows. This is the correct behavior for multi-turn
        conversations: each assistant turn gets its own UUID row.
        """
        dims = result.dimensions
        usage = result.token_usage

        with self.connection:
            self.connection.execute(
                """
                INSERT OR REPLACE INTO eval_results (
                    id, mode, score, passed,
                    accuracy, consistency, task_success, hallucination_risk,
                    reasoning,
                    prompt_tokens, completion_tokens, total_tokens,
                    cost_usd, model, judge_model,
                    timestamp, convo_id, threshold,
                    eval_input_prompt, eval_input_output,
                    golden_dataset_id
                ) VALUES (
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?
                )
                """,
                (
                    result.id,
                    result.mode.value,
                    result.score,
                    1 if result.passed else 0,
                    dims.accuracy if dims else None,
                    dims.consistency if dims else None,
                    dims.task_success if dims else None,
                    dims.hallucination_risk.value if dims else None,
                    result.reasoning,
                    usage.prompt_tokens if usage else None,
                    usage.completion_tokens if usage else None,
                    usage.total_tokens if usage else None,
                    result.cost_usd,
                    result.model,
                    result.judge_model,
                    result.timestamp or _utc_now_iso(),
                    result.convo_id,
                    result.threshold,
                    result.eval_input_prompt,
                    eval_input.output,
                    result.golden_dataset_id,
                ),
            )

    # ---------------------------------------------------------------------------
    # Read — EvalResult
    # ---------------------------------------------------------------------------

    def get_by_id(self, result_id: str) -> EvalResult | None:
        """Fetch a single EvalResult by UUID. Returns None if not found."""
        row = self.connection.execute(
            "SELECT * FROM eval_results WHERE id = ?", (result_id,)
        ).fetchone()
        return _row_to_result(row) if row else None

    def get_by_convo_id(self, convo_id: str) -> list[EvalResult]:
        """Fetch all EvalResults for a given Cortex conversation."""
        rows = self.connection.execute(
            "SELECT * FROM eval_results WHERE convo_id = ? ORDER BY timestamp ASC",
            (convo_id,),
        ).fetchall()
        return [_row_to_result(r) for r in rows]

    def get_by_model(self, model: str, since: str | None = None) -> list[EvalResult]:
        """Fetch results filtered by model, optionally since a timestamp.

        Args:
            model: Exact model string (e.g. "gpt-4o").
            since: ISO-8601 timestamp (UTC, no tz suffix). If provided, returns
                   only results with timestamp >= since.
        """
        if since:
            rows = self.connection.execute(
                """
                SELECT * FROM eval_results
                WHERE model = ? AND timestamp >= ?
                ORDER BY timestamp ASC
                """,
                (model, since),
            ).fetchall()
        else:
            rows = self.connection.execute(
                "SELECT * FROM eval_results WHERE model = ? ORDER BY timestamp ASC",
                (model,),
            ).fetchall()
        return [_row_to_result(r) for r in rows]

    def get_since(self, since: str) -> list[EvalResult]:
        """Fetch all EvalResults with timestamp >= since (ISO-8601, UTC)."""
        rows = self.connection.execute(
            "SELECT * FROM eval_results WHERE timestamp >= ? ORDER BY timestamp ASC",
            (since,),
        ).fetchall()
        return [_row_to_result(r) for r in rows]

    def get_all(self) -> list[EvalResult]:
        """Fetch all EvalResults ordered by timestamp descending."""
        rows = self.connection.execute(
            "SELECT * FROM eval_results ORDER BY timestamp DESC"
        ).fetchall()
        return [_row_to_result(r) for r in rows]

    def get_pass_rate(
        self,
        model: str | None = None,
        since: str | None = None,
    ) -> float:
        """Calculate pass rate (passed / total) with optional filters.

        Returns 0.0 if no matching rows exist.
        """
        params: list[Any] = []
        clauses: list[str] = []

        if model:
            clauses.append("model = ?")
            params.append(model)
        if since:
            clauses.append("timestamp >= ?")
            params.append(since)

        # SAFETY: clauses must only contain hardcoded strings, never user input.
        # All actual values are passed via parameterized ? placeholders.
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        row = self.connection.execute(
            f"SELECT COUNT(*) as total, SUM(passed) as total_passed "
            f"FROM eval_results {where}",
            params,
        ).fetchone()

        total = row["total"] or 0
        total_passed = row["total_passed"] or 0
        return total_passed / total if total > 0 else 0.0

    def close(self) -> None:
        """Close the database connection.

        After close(), the DAO must not be used. Re-create a new EvalDAO instance
        if the DB needs to be reopened (e.g. in a new thread).
        """
        self.connection.close()

    # ---------------------------------------------------------------------------
    # Golden Dataset CRUD
    # ---------------------------------------------------------------------------

    def save_golden_dataset(self, name: str, cases: list[GoldenCase]) -> str:
        """Insert a new golden dataset.

        DBv2-F4: name is BINARY (case-sensitive), stripped before insert.
        Empty name after strip raises ConfigurationError.
        DBv2-F8: returns dataset_id (UUID str). On IntegrityError (duplicate name),
        raises DuplicateDatasetNameError.

        Args:
            name: Human-readable unique name. Stripped. BINARY case-sensitive.
            cases: List of GoldenCase objects. Serialized to JSON for storage.

        Returns:
            dataset_id (UUID str) of the newly inserted dataset.

        Raises:
            ConfigurationError: If name is empty after strip.
            DuplicateDatasetNameError: If name already exists.
        """
        import uuid as _uuid
        name = name.strip()
        if not name:
            raise ConfigurationError("name must not be empty")

        dataset_id = str(_uuid.uuid4())
        cases_json = json.dumps(
            [{"input": c.input, "expected_output": c.expected_output} for c in cases],
            ensure_ascii=False,
        )
        created_at = _utc_now_iso()

        try:
            with self.connection:
                self.connection.execute(
                    """
                    INSERT INTO golden_datasets (id, name, cases_json, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (dataset_id, name, cases_json, created_at),
                )
        except sqlite3.IntegrityError as exc:
            raise DuplicateDatasetNameError(
                f"A golden dataset named {name!r} already exists."
            ) from exc

        return dataset_id

    def get_golden_dataset(
        self, dataset_id: str
    ) -> tuple[str, str, list[GoldenCase]] | None:
        """Fetch a golden dataset by primary-key ID.

        DBv2-F9: separate from get_golden_dataset_by_name (PK lookup).

        Returns:
            Tuple of (id, name, cases) or None if not found.
            cases is deserialized from JSON back to list[GoldenCase].
        """
        row = self.connection.execute(
            "SELECT * FROM golden_datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if row is None:
            return None
        return _row_to_golden_dataset(row)

    def get_golden_dataset_by_name(
        self, name: str
    ) -> tuple[str, str, list[GoldenCase]] | None:
        """Fetch a golden dataset by UNIQUE name.

        DBv2-F9: separate from get_golden_dataset (PK lookup).
        DBv2-F4: name is stripped before SELECT.

        Returns:
            Tuple of (id, name, cases) or None if not found.
        """
        name = name.strip()
        if not name:
            raise ConfigurationError("name must not be empty")
        row = self.connection.execute(
            "SELECT * FROM golden_datasets WHERE name = ?", (name,)
        ).fetchone()
        if row is None:
            return None
        return _row_to_golden_dataset(row)

    def list_golden_datasets(self) -> list[tuple[str, str, int, str]]:
        """List all golden datasets.

        DBv2-F10: uses SQL json_array_length for case_count — no Python-side
        JSON parsing.

        Returns:
            List of (id, name, case_count, created_at) tuples,
            ordered by created_at DESC.
        """
        rows = self.connection.execute(
            """
            SELECT id, name, json_array_length(cases_json) AS case_count, created_at
            FROM golden_datasets
            ORDER BY created_at DESC
            """
        ).fetchall()
        return [(r["id"], r["name"], r["case_count"], r["created_at"]) for r in rows]

    def delete_golden_dataset(self, dataset_id: str) -> bool:
        """Delete a golden dataset by ID.

        FK ON DELETE SET NULL ensures eval_results.golden_dataset_id is
        nullified for any results that referenced this dataset.

        Returns:
            True if a row was deleted, False if not found.
        """
        with self.connection:
            cursor = self.connection.execute(
                "DELETE FROM golden_datasets WHERE id = ?", (dataset_id,)
            )
        return cursor.rowcount > 0

    # ---------------------------------------------------------------------------
    # v0.3 — optimization_runs DAO methods
    # ---------------------------------------------------------------------------

    def save_optimization_run(
        self,
        *,
        run_id: str,
        mode: str,
        baseline_text: str,
        baseline_score: float,
        baseline_cost: int,
        best_text: str,
        best_score: float,
        best_cost: int,
        threshold: float,
        iterations: int,
        history_json: str,
        reason_for_stop: str,
        config_json: str,
        total_cb_spent: int,
        created_at: str | None = None,
    ) -> None:
        """Persist an OptimizationRun result.

        DB HIGH-3: Uses INSERT OR IGNORE — first save wins. Subsequent calls
        with the same run_id are silently ignored, preserving the original
        created_at and preventing drift if the caller retries on transient errors.

        DB MEDIUM-7: Optional created_at parameter allows callers to supply
        a deterministic timestamp (useful for tests and replay scenarios).
        If omitted, the current UTC time is used.

        Args:
            run_id: Unique identifier for this run.
            mode: 'prompt' or 'tool_desc'.
            baseline_text: The original (un-optimized) text.
            baseline_score: Quality score of the baseline (0.0–1.0).
            baseline_cost: CB cost of the baseline.
            best_text: The optimized text chosen as best.
            best_score: Quality score of best.
            best_cost: CB cost of best.
            threshold: Quality threshold used during optimization.
            iterations: Number of iterations completed.
            history_json: JSON-serialized list[IterationLog].
            reason_for_stop: StopReason value string.
            config_json: JSON-serialized optimizer config snapshot.
            total_cb_spent: Total CB consumed by this run.
            created_at: Optional ISO-8601 UTC timestamp; defaults to now.
        """
        ts = created_at or _utc_now_iso()
        # DB HIGH-1: DO NOT wrap these statements in ``with self.connection:``.
        # This DML follows DDL in the migration path. Using ``with conn:`` after DDL
        # desynchronizes the context manager's BEGIN/COMMIT state in SQLite.
        # Use explicit execute + commit instead.
        self.connection.execute(
            """
            INSERT OR IGNORE INTO optimization_runs
                (id, created_at, mode,
                 baseline_text, baseline_score, baseline_cost,
                 best_text, best_score, best_cost,
                 threshold, iterations,
                 history_json, reason_for_stop, config_json, total_cb_spent)
            VALUES
                (?, ?, ?,
                 ?, ?, ?,
                 ?, ?, ?,
                 ?, ?,
                 ?, ?, ?, ?)
            """,
            (
                run_id, ts, mode,
                baseline_text, baseline_score, baseline_cost,
                best_text, best_score, best_cost,
                threshold, iterations,
                history_json, reason_for_stop, config_json, total_cb_spent,
            ),
        )
        self.connection.commit()

    def get_optimization_run(self, run_id: str) -> dict | None:
        """Fetch a single optimization run by ID, including full history.

        Returns:
            dict with all columns, or None if not found.
        """
        row = self.connection.execute(
            "SELECT * FROM optimization_runs WHERE id = ?", (run_id,)
        ).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_optimization_runs(
        self,
        *,
        mode: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        """List optimization runs with SUMMARY columns only.

        DB MEDIUM-4: Does NOT fetch history_json, baseline_text, or best_text
        in list queries — these can be large blobs. Use get_optimization_run()
        to fetch full details for a single run.

        DB MEDIUM-5: Query uses the composite index (mode, created_at DESC)
        efficiently for both filtered and unfiltered list queries.

        Args:
            mode: Optional filter — 'prompt' or 'tool_desc'. If None, all runs.
            limit: Maximum number of rows to return (default 50).

        Returns:
            List of summary dicts with keys:
            id, mode, created_at, baseline_score, baseline_cost,
            best_score, best_cost, reason_for_stop, total_cb_spent, iterations.
        """
        summary_cols = (
            "id, mode, created_at, baseline_score, baseline_cost, "
            "best_score, best_cost, reason_for_stop, total_cb_spent, iterations"
        )
        if mode is not None:
            rows = self.connection.execute(
                f"SELECT {summary_cols} FROM optimization_runs "
                "WHERE mode = ? ORDER BY created_at DESC LIMIT ?",
                (mode, limit),
            ).fetchall()
        else:
            rows = self.connection.execute(
                f"SELECT {summary_cols} FROM optimization_runs "
                "ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Row -> EvalResult conversion
# ---------------------------------------------------------------------------


def _safe_col(row: sqlite3.Row, key: str, default: object = None) -> object:
    """Safely get a column value from a row, returning default if column doesn't exist."""
    try:
        return row[key]
    except IndexError:
        return default


def _row_to_result(row: sqlite3.Row) -> EvalResult:
    """Convert a sqlite3.Row from eval_results into an EvalResult dataclass.

    Uses _safe_col for columns that may not exist in older schema versions
    (e.g. rows read during migration testing with a partial v2 schema).
    """
    dims: EvalDimensions | None = None
    accuracy = _safe_col(row, "accuracy")
    hallucination_risk_val = _safe_col(row, "hallucination_risk")
    if accuracy is not None and hallucination_risk_val is not None:
        hr_val = str(hallucination_risk_val)
        try:
            hr = HallucinationRisk(hr_val)
        except ValueError as exc:
            from llm_eval.exceptions import LLMEvalError
            raise LLMEvalError(
                f"Corrupt row: invalid hallucination_risk value {hr_val!r}"
            ) from exc
        dims = EvalDimensions(
            accuracy=float(accuracy),
            consistency=float(_safe_col(row, "consistency") or 0.0),
            task_success=float(_safe_col(row, "task_success") or 0.0),
            hallucination_risk=hr,
        )

    usage: TokenUsage | None = None
    prompt_tokens = _safe_col(row, "prompt_tokens")
    if prompt_tokens is not None:
        usage = TokenUsage(
            prompt_tokens=int(prompt_tokens),
            completion_tokens=int(_safe_col(row, "completion_tokens") or 0),
            total_tokens=int(_safe_col(row, "total_tokens") or 0),
        )

    # golden_dataset_id may not exist in old rows
    golden_dataset_id: str | None = _safe_col(row, "golden_dataset_id")  # type: ignore[assignment]

    return EvalResult(
        id=str(row["id"]),
        mode=EvalMode(row["mode"]),
        score=float(row["score"]),
        passed=bool(row["passed"]),
        dimensions=dims,
        reasoning=str(_safe_col(row, "reasoning") or ""),
        token_usage=usage,
        cost_usd=float(_safe_col(row, "cost_usd") or 0.0),
        model=str(row["model"]),
        judge_model=str(_safe_col(row, "judge_model") or ""),
        timestamp=str(row["timestamp"]),
        convo_id=_safe_col(row, "convo_id"),  # type: ignore[arg-type]
        threshold=float(_safe_col(row, "threshold") or 0.7),
        eval_input_prompt=str(_safe_col(row, "eval_input_prompt") or ""),
        golden_dataset_id=golden_dataset_id,
    )


def _row_to_golden_dataset(
    row: sqlite3.Row,
) -> tuple[str, str, list[GoldenCase]]:
    """Convert a sqlite3.Row from golden_datasets into a tuple."""
    cases_raw = json.loads(row["cases_json"])
    cases = [
        GoldenCase(input=c["input"], expected_output=c["expected_output"])
        for c in cases_raw
    ]
    return (row["id"], row["name"], cases)

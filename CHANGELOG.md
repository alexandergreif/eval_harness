# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-05-24

### Added

- **Pareto-Front Prompt Optimizer** (`llm_eval.optimizer`):
  - `ParetoOptimizer` — parallel-sampling shrink loop with Pareto-front selection.
    Stops on: CONVERGED, BUDGET_EXHAUSTED, QUALITY_THRESHOLD_UNREACHABLE, MAX_ITER, ABORTED.
  - `PromptEvalHarness` — scratch-agent-task pattern (DEC-9): creates a scratch
    agent task per variant, runs test queries, judges outputs, and deletes the task
    in `finally:` to prevent orphaned tasks.
  - `ToolAuditHarness` — scores tool descriptions via fidelity-judge LLM (0.0–1.0),
    measures token-footprint CB contribution.
  - 5 shrink strategies: `CompressMarkup` (deterministic), `RemoveExamples`,
    `DropPoliteness`, `UseShorthand`, `StripRationale` (LLM-driven via Haiku).
  - `pareto_front()` — strict-dominance Pareto filter preserving input order.
  - `EvalScore` dataclass (DEC-10 partial Inspect-AI alignment): value, cb_cost,
    cost_variance, answer, explanation, metadata fields.
  - `FailureReason` enum for structured per-variant failure tracking.
  - `StopReason.EVAL_LIKELY_BROKEN` for broken-eval detection.
  - `cancel_event: threading.Event` on `ParetoOptimizer` for graceful UI abort (GAP-2).

- **CB Cost Estimator** (`llm_eval.optimizer.cost_estimator`):
  - `CB_RATE_TABLE` — 13 models lifted from Botticelli `compute_block/constants.py`.
  - `estimate_cb_cost()` — ceil-rounded CB cost from token counts.
  - `count_tokens()` — tiktoken cl100k_base for known models; char÷4 fallback.
  - `estimate_input_only()` — input-side CB contribution for tool descriptions.

- **BlockbrainClient v0.3 methods**:
  - `create_agent_task(bot_id, prompt)` → agent_task_id
  - `delete_agent_task(agent_task_id)` — idempotent 404-swallowing
  - `run_shrink_prompt(instruction, content)` → str (Haiku-based shrink)
  - `run_user_input(bot_id, agent_task_id, user_input)` → `UserInputResponse`
  - `UserInputResponse` dataclass (text, model, raw)

- **EvalConfig v0.3 fields**:
  - `shrink_bot_id: str | None` (env: `BLOCKBRAIN_SHRINK_BOT_ID`)
  - `shrink_agent_task_id: str | None` (env: `BLOCKBRAIN_SHRINK_AGENT_TASK_ID`)

- **Schema v4 migration** (`optimization_runs` table):
  - `CHECK(created_at GLOB ...)` and `CHECK(mode IN ('prompt', 'tool_desc'))` constraints
  - `INSERT OR IGNORE` first-save-wins semantics
  - Composite index `(mode, created_at DESC)` for efficient list queries
  - `list_optimization_runs()` returns SUMMARY columns only (no large blobs)
  - Optional `created_at` parameter for deterministic timestamps in tests

- **Streamlit UI pages 6 & 7**:
  - Page 6 — Prompt Optimizer: TWO separate query textareas (happy-path / refusal),
    no `st.form`, validation on-submit, auto-polling with `st.status` + `st.rerun()`,
    Stop button for graceful abort, failure-reason badges `[TIMEOUT]`, `[NET]` etc.,
    user-facing error copy by category.
  - Page 7 — Tool-Description Audit: per-tool Accept/Dismiss buttons, `st.code`
    suggestion preview, self-documenting patch JSON with `instruction` field, batch
    download of accepted patches.
  - `optimizer_widgets.py`: Plotly Pareto scatter with Set2 colorscale,
    ±0.5% jitter, cluster-warning, variance as `st.metric`; diff view with
    radio toggle between side-by-side and unified diff.
  - `optimizer_background.py`: extended `RunHandle` with cancel_event,
    progress_lines, current_iter, total_iter, cumulative_cb, error_category.

### Changed

- `pyproject.toml`: version bumped to 0.3.0; `tiktoken>=0.7,<1` added to
  dependencies; `plotly>=5.20,<6` added to `[ui]` optional dependencies.
- `llm_eval/__init__.py`: all optimizer types, classes, and functions exported
  in `__all__`.
- Schema version bumped from 3 → 4. Fresh installs land at v4 directly.

### Fixed

- DB HIGH-1: Added inline warning comment in v4 migration block to never wrap
  `INSERT INTO schema_version` in `with self.connection:` after DDL.

### Test Coverage

- 313 passed, 1 skipped (from 253 in v0.2).
- New optimizer test modules: `test_types.py`, `test_front.py`,
  `test_cost_estimator.py`, `test_strategies.py`, `test_harness.py`,
  `test_pareto.py`, `test_optimizer_end_to_end.py`.
- 6 new DAO tests for schema v4 (migration, round-trip, first-save-wins,
  list summary, mode filter, deterministic created_at).

## [0.2.0] - 2026-05-23

### Added

- **Golden Dataset mode** — Full implementation replacing NotImplementedError stub:
  - Layered strategy per case: exact match → cosine similarity → LLM-judge fallback
  - `GoldenRunner` class with `sentence-transformers/all-MiniLM-L6-v2` (revision-pinned)
  - `GoldenCaseResult` dataclass with strategy, score, and reasoning per case
  - `EvalResult.golden_dataset_id` field linking results to persisted datasets
  - `GOLDEN_EMBEDDING_MODEL` env var for model override

- **Golden Dataset persistence** — Schema v3 migration:
  - `golden_datasets` table: id, name (UNIQUE BINARY), cases_json (CHECK json_valid), created_at
  - `eval_results.golden_dataset_id` FK with ON DELETE SET NULL
  - Atomic migration from v2 with FK-registration assertion (DBv2-F1)
  - DAO methods: `save_golden_dataset()`, `get_golden_dataset()`, `get_golden_dataset_by_name()`,
    `list_golden_datasets()` (SQL json_array_length for count), `delete_golden_dataset()`
  - `DuplicateDatasetNameError` raised on UNIQUE constraint violation

- **BlockbrainClient.fetch_active_bot_details(bot_id)** — Fetches bot detail including
  `agentTaskCategories[].agentTasks[]` for UI agent-task dropdown population

- **Streamlit Eval Workbench UI** (`llm_eval_ui/`) — Optional UI extra (`pip install -e '.[ui]'`):
  - `app.py` — Entry point (launch: `streamlit run llm_eval_ui/app.py --server.address localhost`)
  - `state.py` — UISettings TOML I/O with XDG path, env-var precedence, build_eval_config()
  - `widgets.py` — Reusable: setup_guard, error_panel, pass_fail_badge, dimension_metrics, eval_result_card
  - `pages/1_Configuration.py` — Merged Settings + Bot config with agent-task dropdown
  - `pages/2_Run_Eval.py` — st.radio mode selector, st.status progress, result card
  - `pages/3_Golden_Datasets.py` — Upload/view/delete datasets with read-only dataframe
  - `pages/4_History.py` — PII-redact toggle, st.dataframe single-row selection, detail panel
  - `pages/5_Charts.py` — Time-window radio, score-over-time, pass-rate, cost charts

### Security (V0.2)

- V0.2-SEC-1: TOML API key at `$XDG_CONFIG_HOME/llm_eval/ui_settings.toml`, chmod 0o600
  on every write, env var precedence, warning caption on save
- V0.2-SEC-2: `.streamlit/config.toml` pins `server.address = localhost`, runtime warning
  if bound to other address
- V0.2-SEC-3: File upload validation — 1MB limit, 10,000 case cap, 50,000 char field cap,
  per-call csv.field_size_limit
- V0.2-SEC-4: Golden fallback routes through JudgeRunner (SEC-F5 XML-delimiter defense inherited)
- V0.2-SEC-5: Embedding model pinned to verified revision SHA
- V0.2-SEC-6: PII redact toggle in History sidebar (default OFF, prominently documented)
- V0.2-SEC-7: Save validates base_url starts with https:// before writing TOML
- V0.2-SEC-11: error_panel() uses str(e) only — never repr or traceback

### Changed

- `pyproject.toml` version bumped to 0.2.0
- `sentence-transformers>=3.0,<4` added as required dependency (needed for Golden mode)
- `[ui]` optional extra: `streamlit>=1.40,<2`, `tomli-w>=1.0,<2`
- `[dev]` extra: `pytest-cov>=5.0` added
- `setuptools.packages.find` extended to include `llm_eval_ui*`
- `run_eval(mode=GOLDEN)` now routes to `GoldenRunner` instead of raising `GoldenModeNotImplementedError`
- Schema version bumped from 2 to 3
- `_row_to_result()` uses `_safe_col()` fallback for schema-version robustness

### Test Coverage

- Total: 253 passed, 1 skipped (up from 130 passed, 1 skipped in v0.1.0)
- Overall code coverage: 85%
- New test modules: test_golden.py (replaced stub), test_ui_state.py, test_file_parser.py, test_v02_gap_fill.py (V0.2-specific coverage)
- 7 security hardening validation tests (V0.2-SEC-*)
- 3 UX mustache tests for Streamlit pages

## [0.1.0] - 2026-05-23

### Added

- **LLM-as-Judge evaluation mode:** Evaluate LLM outputs using a dedicated Judge-Bot running on the Blockbrain API.
  - Core functions: `run_eval()`, `run_eval_for_conversation()`, `run_batch_eval()`
  - Per-output scoring across dimensions: accuracy, consistency, task_success, hallucination_risk
  - Configurable evaluation criteria and score thresholds
  - Cost tracking per LLM model (gpt-4o, gpt-4o-mini, claude-3-5-sonnet, claude-opus-4, etc.)

- **Blockbrain API integration:** HTTP client for Blockbrain Cortex API
  - Create ephemeral evaluation conversations
  - Send judge requests with non-streaming responses
  - Fetch and delete conversation messages

- **SQLite persistence:** Local audit trail and analytics
  - Automatic schema migration (version 2)
  - Indexed queries: by conversation, model, timestamp, pass rate
  - File permissions (0o600) for PII protection
  - WAL journal mode for concurrent read access during batch writes

- **Python-only public API:** Library interface for Cortex workflows (no CLI or REST API in MVP)
  - `EvalInput`, `EvalResult`, `EvalDimensions`, `EvalConfig` dataclasses
  - `EvalMode` enum (JUDGE, GOLDEN) for future extensibility
  - Error hierarchy: `LLMEvalError` base with specific subclasses (`ConfigurationError`, `BlockbrainAPIError`, `JudgeParseError`, `GoldenModeNotImplementedError`)

- **Security hardening (10 specialist items):**
  - SEC-F1: API key redaction in exception messages and logs
  - SEC-F2: HTTPS-only enforcement for Blockbrain base URL
  - SEC-F3: Disable HTTP redirects to prevent credential leakage
  - SEC-F4: Configurable HTTP timeouts (default 60s connect, 120s read)
  - SEC-F5: Prompt injection mitigation via XML delimiters and anti-injection system clause (German + English)
  - SEC-F6: Response size cap (64 KB) to prevent ReDoS attacks
  - SEC-F7: SQLite database file permissions (0o600)
  - SEC-F8: Ephemeral conversation cleanup in finally: block to prevent resource leaks
  - SEC-F10: .gitignore excludes .env, *.db, __pycache__, .venv, etc.
  - SQL injection prevention: all WHERE clauses use parameterized queries

- **Comprehensive test suite:** 130 tests, 97% code coverage
  - Unit tests for types, config, cost calculation, metrics
  - Integration tests for Blockbrain client (mocked HTTP)
  - DAO/persistence tests with SQLite schema validation
  - Runner entrypoint tests (end-to-end, golden mode stub)
  - Security hardening validation tests
  - Prompt structure and injection defense tests

### Noted

- **Golden Dataset Mode (deferred):** `EvalMode.GOLDEN` is defined in the API contract but raises `GoldenModeNotImplementedError` when called. Implementation pending decision on similarity strategy (cosine distance, semantic search, etc.).

- **Token Counting Limitation:** Blockbrain API does not return token counts in judge responses. Token usage and cost estimates are therefore 0.0 / None until integration with a token-counting library.

- **Parse Error Context (F8, LOW):** When a judge response contains multiple fenced JSON blocks and none are valid, the error message is generic ("No valid JSON found in any fenced block") rather than context-aware. This is a diagnostic quality issue only; the correct exception type is always raised.

- **No Webhook Trigger:** Evaluation is pull-based. Automatic triggers on Blockbrain events are not yet implemented.

[0.1.0]: https://github.com/blockbrain/eval_layer/releases/tag/v0.1.0

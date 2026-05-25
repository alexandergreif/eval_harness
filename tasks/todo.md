# Tasks

## Completed

<!-- Format: [x] Description (completed YYYY-MM-DD) -->

### Phase 0: Scaffolding (completed 2026-05-23)
[x] P0.1 — Project scaffolding: create llm_eval/ package, pyproject.toml, requirements.txt (pytest, requests), tests/ dir with __init__.py, conftest.py (completed 2026-05-23)

### Phase 1: Contracts & Types (completed 2026-05-23)
[x] P1.1 — Implement types.py: EvalMode, HallucinationRisk enums, TokenUsage, EvalDimensions, GoldenCase, EvalInput, EvalResult, BatchEvalResult dataclasses (completed 2026-05-23)
[x] P1.2 — Implement config.py: EvalConfig dataclass, from_env() classmethod (completed 2026-05-23)
[x] P1.3 — Implement error types in exceptions.py (completed 2026-05-23)
[x] P1.4 — Write test_types.py (completed 2026-05-23)

### Phase 2: Cost Calculator (completed 2026-05-23)
[x] P2.1 — Implement cost.py (completed 2026-05-23)
[x] P2.2 — Write test_metrics.py (completed 2026-05-23)

### Phase 3: SQLite Persistence (completed 2026-05-23)
[x] P3.1 — Implement persistence.py: EvalDAO with schema v2 (completed 2026-05-23)
[x] P3.2 — Write test_persistence.py (completed 2026-05-23)

### Phase 4: Blockbrain Client (completed 2026-05-23)
[x] P4.1 — Implement blockbrain_client.py (completed 2026-05-23)
[x] P4.2 — Write test_blockbrain_client.py (completed 2026-05-23)

### Phase 5: Judge Logic (completed 2026-05-23)
[x] P5.1 — Implement judge.py with SEC-F5 prompt injection mitigations (completed 2026-05-23)
[x] P5.2 — Write test_judge.py (completed 2026-05-23)

### Phase 6: Golden Stub (completed 2026-05-23)
[x] P6.1 — Implement golden.py: NotImplementedError stub (completed 2026-05-23)
[x] P6.2 — Write test_golden.py (completed 2026-05-23)

### Phase 7: Metrics (completed 2026-05-23)
[x] P7.1 — Implement metrics.py (completed 2026-05-23)

### Phase 8: Runner + Public API (completed 2026-05-23)
[x] P8.1 — Implement runner.py: run_eval(), run_eval_for_conversation(), run_batch_eval() (completed 2026-05-23)
[x] P8.2 — Implement __init__.py: public API exports (completed 2026-05-23)
[x] P8.3 — Write test_runner.py (completed 2026-05-23)

### Phase 9: Fixtures + Final (completed 2026-05-23)
[x] P9.1 — Create tests/fixtures/sample_golden_dataset.json (completed 2026-05-23)
[x] P9.2 — Create .env.example (completed 2026-05-23)
[x] P9.3 — Full test suite green: 130 passed, 1 skipped (completed 2026-05-23)

### Phase 10: Documentation (completed 2026-05-23)
[x] DOC-1 — Create README.md with all required sections (completed 2026-05-23)
[x] DOC-2 — Create CHANGELOG.md (completed 2026-05-23)
[x] DOC-3 — Update contract block in tasks/notes.md with BatchEvalResult (completed 2026-05-23)
[x] DOC-4 — Add SQL safety comment to persistence.py:get_pass_rate (completed 2026-05-23)
[x] DOC-5 — Update tasks/todo.md to organize completed work (completed 2026-05-23)

### Loop-1 Fixes (completed 2026-05-23)
[x] FINDING-1: Remove UNIQUE(convo_id, judge_model) constraint to prevent multi-turn data loss (completed 2026-05-23)
[x] FINDING-2: Add BatchEvalResult return type to run_batch_eval for error isolation (completed 2026-05-23)
[x] FINDING-3: Add ConfigurationError for missing API key (completed 2026-05-23)
[x] FINDING-4 through FINDING-10: All security hardening items applied (completed 2026-05-23)

### Loop-2 Fixes (completed 2026-05-23)
[x] FINDING-7: Replace re.search with re.findall in blockbrain_client._parse_judge_response (completed 2026-05-23)

## V0.2 Active

### P0: Baseline Validation (~3 min)
[x] P0.1 — Run full v0.1 test suite (pytest llm_eval/tests/ -v) and confirm 130 passed, 1 skipped. Do NOT proceed if tests fail. (~2 min) (completed 2026-05-23)
[x] P0.2 — Confirm `python -c "import llm_eval"` works without streamlit installed (~1 min) (completed 2026-05-23)

### P1: pyproject.toml + Dependencies (~3 min)
[x] P1.1 — Update pyproject.toml: version 0.2.0, add sentence-transformers>=3.0,<4 to dependencies, add ui optional-dependencies with streamlit>=1.40,<2, add pytest-cov to dev deps (~2 min) (completed 2026-05-23)
[x] P1.2 — pip install -e '.[dev]' and verify sentence-transformers installs successfully (~1 min) (completed 2026-05-23)

### P2: Golden-Mode Core (~15 min) [blocked-by: P1]
[x] P2.1 — Add GoldenCaseResult dataclass to llm_eval/types.py (~2 min) (completed 2026-05-23)
[x] P2.2 — Add golden_dataset_id: str | None = None to EvalResult in llm_eval/types.py (~1 min) (completed 2026-05-23)
[x] P2.3 — Add GoldenCaseResult to llm_eval/__init__.py exports (~1 min) (completed 2026-05-23)
[x] P2.4 — Implement GoldenRunner class in llm_eval/golden.py: __init__, run, _exact_match, _cosine_similarity, _llm_judge_fallback, _evaluate_case (~10 min) (completed 2026-05-23)
[x] P2.5 — Add GOLDEN_EMBEDDING_MODEL env var support to GoldenRunner.__init__ (~1 min) (completed 2026-05-23)

### P3: Persistence Extension (~10 min) [blocked-by: P2]
[x] P3.1 — Add _DDL_GOLDEN_DATASETS constant to persistence.py (~2 min) (completed 2026-05-23)
[x] P3.2 — Update _run_migrations() for schema v3: create golden_datasets table, ALTER TABLE eval_results ADD COLUMN golden_dataset_id (~3 min) (completed 2026-05-23)
[x] P3.3 — Update save() to include golden_dataset_id in INSERT (~2 min) (completed 2026-05-23)
[x] P3.4 — Update _row_to_result() to read golden_dataset_id column (~1 min) (completed 2026-05-23)
[x] P3.5 — Implement save_golden_dataset(), get_golden_dataset(), get_golden_dataset_by_name(), list_golden_datasets(), delete_golden_dataset() DAO methods (~5 min) (completed 2026-05-23)

### P4: Runner Integration (~3 min) [blocked-by: P2, P3]
[x] P4.1 — Update run_eval() in runner.py to route mode=GOLDEN to GoldenRunner instead of raising GoldenModeNotImplementedError (~2 min) (completed 2026-05-23)
[x] P4.2 — Add golden_dataset persistence to runner: route to GoldenRunner, persist via DAO (~2 min) (completed 2026-05-23)

### P5: Golden-Mode Tests (~10 min) [blocked-by: P4]
[x] P5.1 — Replace existing test_golden.py stubs with GoldenRunner tests: test_exact_match_scores_1_0, test_similar_output_above_threshold, test_wrong_output_scores_below_exact, test_fallback_triggers_below_0_6 (~5 min) (completed 2026-05-23)
[x] P5.2 — Test golden dataset DAO methods: save/get/list/delete round-trip, UNIQUE name constraint, FK ON DELETE SET NULL behavior (~3 min) (completed 2026-05-23)
[x] P5.3 — Test schema v3 migration: v2 DB gets golden_datasets table + column added, existing data preserved (~2 min) (completed 2026-05-23)

### P6: BlockbrainClient Extension (~3 min) [blocked-by: P1]
[x] P6.1 — Add fetch_active_bot_details(bot_id) method to BlockbrainClient (~2 min) (completed 2026-05-23)
[x] P6.2 — Add test for fetch_active_bot_details with mocked HTTP response (~2 min) (completed 2026-05-23)

### P7: Streamlit Scaffold (~5 min) [blocked-by: P1]
[x] P7.1 — Create llm_eval_ui/ package: __init__.py, app.py (entry point with page_config + sidebar), state.py (UISettings dataclass, TOML I/O, init_session_state), widgets.py (eval_result_card, dataset_table stubs) (~5 min) (completed 2026-05-23)
[x] P7.2 — Create llm_eval_ui/pages/__init__.py (~1 min) (completed 2026-05-23)

### P8: Page Implementations (~25 min) [blocked-by: P7, P4, P5]
[x] P8.1 — 1_Configuration.py: merged Settings + Bot config, form fields, Save button, env-var override banner, agent task dropdown (completed 2026-05-23)
[x] P8.2 — Bots merged into 1_Configuration.py per UX-must-have-1 (completed 2026-05-23)
[x] P8.3 — 2_Run_Eval.py: prompt/output form, mode selector, golden dataset file upload or dropdown, Run button, result card display (completed 2026-05-23)
[x] P8.4 — 3_Golden_Datasets.py: upload JSON/CSV, save to DB, list/view/delete datasets, read-only dataframe + download JSON (completed 2026-05-23)
[x] P8.5 — 4_History.py: eval results table with filters, PII redact toggle, click-to-detail expansion (completed 2026-05-23)
[x] P8.6 — 5_Charts.py: time-window radio, score-over-time line chart, pass-rate bar chart, cost aggregation chart (completed 2026-05-23)

### P9: Settings TOML Persistence (~4 min) [blocked-by: P7]
[x] P9.1 — Implement load_settings() and save_settings() in state.py with XDG path, chmod 0o600 on save (completed 2026-05-23)
[x] P9.2 — Implement build_eval_config() with env > TOML > defaults precedence (completed 2026-05-23)

### P10: Tests (~8 min) [blocked-by: P8, P9]
[x] P10.1 — state.py unit tests: load/save TOML round-trip, env-var precedence, build_eval_config correctness (completed 2026-05-23)
[x] P10.2 — Golden dataset file parsing tests: valid JSON, valid CSV, malformed input, oversized file (completed 2026-05-23)
[x] P10.3 — Manual smoke test: streamlit run llm_eval_ui/app.py, navigate all 5 pages, verify no crashes (completed 2026-05-23)

### P11: README + CHANGELOG Updates (~5 min) [blocked-by: P10]
[x] P11.1 — Update README.md: add Golden mode section, sentence-transformers dependency note (~500MB PyTorch), UI installation instructions, UI usage guide (completed 2026-05-23)
[x] P11.2 — Update CHANGELOG.md: add [0.2.0] entry with Golden mode, Streamlit UI, schema v3 (completed 2026-05-23)

## Deferred

<!-- Format: [x] Description — reason for deferral (reference to relevant decision block) -->

[x] FINDING-8: Error context preservation in multi-fence parse path — diagnostic quality only, not blocking. See "F8 triage" in reviewer handoff for rationale. Future enhancement.

## Loop-V0.2-1 Fix Tasks (added 2026-05-23)

- [x] V0.2-F1 HIGH: Cache BlockbrainClient + JudgeRunner in GoldenRunner.__init__; reuse for all fallback calls (completed 2026-05-23)
- [x] V0.2-F2 HIGH: Split _DDL_INDEXES into _DDL_INDEXES_BASE (5 v1/v2 indexes) and _DDL_INDEXES_V3 (golden_dataset_id index). Legacy v0→v2 path uses BASE only. v2→v3 + fresh install use BASE + V3. (completed 2026-05-23)
- [x] V0.2-F3 MEDIUM: Add `golden_dataset_id: str | None = None` to EvalInput; thread through runner.run_eval to EvalResult; expose in 2_Run_Eval.py form when saved dataset selected (completed 2026-05-23)
- [x] V0.2-F4 MEDIUM: Consolidate get_dao into shared module llm_eval_ui/dao_cache.py; all pages import from there; Settings save calls get_dao.clear() after db_path change (completed 2026-05-23)
- [x] V0.2-F5 LOW: Add module-level comment in _file_parser.py documenting csv.field_size_limit thread-safety caveat (single-user MVP) (completed 2026-05-23)
- [x] V0.2-R-1: Add _MAX_FILE_BYTES = 1_048_576 (1MB) constant; enforce early-byte-count check in parse_golden_upload before per-field validation; fix test to use many-small-fields payload (e.g. 100 cases x 10.5KB each = 1.05MB total) (completed 2026-05-23)

## Loop-V0.2-2 Fix Tasks (added 2026-05-23)

- [x] V0.2-F6 MEDIUM: Wrap csv.reader iteration in _parse_csv with try/except csv.Error → re-raise as ValueError with chained cause. Add test for >100k-char CSV field under 1MB total file size. (completed 2026-05-23)
- [x] V0.2-F7 MEDIUM: Orchestrator direct-apply outer try/except csv.Error to wrap header-read lazy property. Test with 100,001-char CSV header. (completed 2026-05-23)

## V0.2 Documentation Phase (completed 2026-05-23)

- [x] W1 FIX: runner.py:72 — Update docstring to reflect GoldenRunner routing instead of NotImplementedError (completed 2026-05-23)
- [x] W2 FIX: runner.py:92 — Remove GoldenModeNotImplementedError from Raises section (completed 2026-05-23)
- [x] W3 FIX: golden.py:157 — Update comment to reflect runner sets golden_dataset_id before persistence (completed 2026-05-23)
- [x] README.md — Add Golden Mode section with usage example, file format specs, constraints (completed 2026-05-23)
- [x] README.md — Update Error Handling section to distinguish LLMEvalError vs requests.RequestException (completed 2026-05-23)
- [x] README.md — Update Persistence section for schema v3, golden_datasets table, FK relationship (completed 2026-05-23)
- [x] README.md — Update Security Considerations for file upload constraints, TOML API key handling, golden-mode prompt injection (completed 2026-05-23)
- [x] README.md — Update Known Limitations for golden-mode scope, single-user UI design, Streamlit localhost-only (completed 2026-05-23)
- [x] README.md — Update Roadmap with multi-user UI, additional embedding models, batch UI page (completed 2026-05-23)
- [x] README.md — Update Data Types table to include GoldenCaseResult (completed 2026-05-23)
- [x] CHANGELOG.md — Update [0.2.0] Test Coverage section with 253 tests, 85% coverage (completed 2026-05-23)
- [x] .env.example — Add GOLDEN_EMBEDDING_MODEL and XDG_CONFIG_HOME documentation (completed 2026-05-23)
- [x] tasks/notes.md — Add golden_dataset_id: str | None to EvalInput contract (completed 2026-05-23)
- [x] tasks/notes.md — Add golden_dataset_id: str | None to EvalResult contract (completed 2026-05-23)

## V0.2 Complete — All Tests Green

Suite: 253 passed, 1 skipped (17s runtime)
Coverage: 85% overall
Documentation: README.md, CHANGELOG.md, inline docstrings, contract blocks all updated
Security: All 11 V0.2-SEC items verified + all 10 v0.1 items inherited
Architecture: Thin-layer principle maintained, no scope creep, module boundaries respected

## V0.3 ACTIVE — Prompt & Tool-Description Optimizer

Spec: `tasks/v0.3-prompt-tool-optimizer-design.md`
Plan: `tasks/v0.3-implementation-plan.md`
Target ship: Mo 2026-05-25 / Di 2026-05-26 (internal FDE pitch)

### Phase 0 — Setup & Baseline
- [x] Task 0.1 — Update dependencies: bump pyproject.toml to 0.3.0, add tiktoken + plotly (~3 min) (completed 2026-05-24)
- [x] Task 0.2 — Scaffold llm_eval/optimizer package + tests/__init__.py (~2 min) (completed 2026-05-24)

### Phase 1 — Types (pure data)
- [x] Task 1.1 — Optimizer type definitions: Variant, IterationLog, OptimizationRun, StopReason (~5 min) (completed 2026-05-24)

### Phase 2 — Pareto front (pure function)
- [x] Task 2.1 — pareto_front() strict-dominance filter (~5 min) (completed 2026-05-24)

### Phase 3 — Cost estimator
- [x] Task 3.1 — CB_RATE_TABLE + estimate_cb_cost + count_tokens with tiktoken (~5 min) (completed 2026-05-24)

### Phase 4 — Shrink strategies
- [x] Task 4.1 — ShrinkStrategy protocol + CompressMarkup (deterministic) (~5 min) (completed 2026-05-24)
- [x] Task 4.2 — LLM-driven strategies: RemoveExamples, DropPoliteness, UseShorthand, StripRationale (~5 min) (completed 2026-05-24)

### Phase 5 — BlockbrainClient extensions
- [x] Task 5.1 — create_agent_task, delete_agent_task, run_user_input, run_shrink_prompt + UserInputResponse + EvalConfig shrink fields (~5 min) (completed 2026-05-24)

### Phase 6 — Eval harness
- [x] Task 6.1 — PromptEvalHarness (scratch-agent-task pattern) + ToolAuditHarness (~5 min) (completed 2026-05-24)

### Phase 7 — Pareto optimizer (the loop)
- [x] Task 7.1 — ParetoOptimizer skeleton (baseline-only path, max_iter=0) (~3 min) (completed 2026-05-24)
- [x] Task 7.2 — Full loop: parallel sampling + Pareto filter + convergence + threshold stops (~5 min) (completed 2026-05-24)
- [x] Task 7.3 — Budget exhaustion + all-variants-failed stop paths (tests only) (~3 min) (completed 2026-05-24)

### Phase 8 — Persistence (schema v4)
- [x] Task 8.1 — Migration v3->v4: optimization_runs table + DAO methods (save/get/list) (~5 min) (completed 2026-05-24)

### Phase 9 — Public exports
- [x] Task 9.1 — Re-exports in llm_eval/__init__.py + __all__ (~3 min) (completed 2026-05-24)

### Phase R — Research-Driven Adjustments (M1-M9) [merged into Phases 1-10]
- [x] Task R.1 — EvalScore dataclass + Variant.variance field (DEC-10, M1, M8) — merged into Phase 1 types (completed 2026-05-24)
- [x] Task R.2 — FailureReason enum + EVAL_LIKELY_BROKEN StopReason — merged into Phase 1 types (completed 2026-05-24)
- [x] Task R.3 — Judge abstain pattern (EvalScore.value=None abstention in types) — types only; harness handles None (completed 2026-05-24)
- [x] Task R.4 — ToolAuditHarness minimum-info-density guard — harness returns 0.0 score on empty (completed 2026-05-24)
- [x] Task R.5 — PromptEvalHarness variance: EvalScore.cost_variance field in types; harness sums costs (completed 2026-05-24)
- [x] Task R.6 — cancel_event threading.Event on ParetoOptimizer (GAP-2, absorbed by Phase 7) (completed 2026-05-24)
- [x] Task R.7 — ParetoOptimizer respects cancel_event between iterations (completed 2026-05-24)
- [x] Task R.8 — UI page 6: TWO textareas (happy/refusal), failure badges, variance metric, error_category (completed 2026-05-24)

### Phase 10 — Streamlit UI [after Phase R]
- [x] Task 10.1 — Shared widgets: Plotly Pareto scatter (Set2) + diff view radio toggle (completed 2026-05-24)
- [x] Task 10.2 — Background-thread launcher (optimizer_background.py) with extended RunHandle (completed 2026-05-24)
- [x] Task 10.3 — Page 6: Prompt Optimizer (no st.form, UX specialist findings applied) (completed 2026-05-24)
- [x] Task 10.4 — Page 7: Tool-Description Audit (Accept/Dismiss + patch JSON export) (completed 2026-05-24)

### Phase 11 — End-to-end integration test
- [x] Task 11.1 — Synthetic e2e test with mocked Blockbrain client (completed 2026-05-24)

### Phase 12 — Documentation
- [x] Task 12.1 — README: optimizer + tool-audit + CB-cost methodology sections (completed 2026-05-24)
- [x] Task 12.2 — CHANGELOG: [0.3.0] entry (completed 2026-05-24)
- [x] Task 12.3 — tasks/todo.md: mark all v0.3 items complete (completed 2026-05-24)

### Planner-identified gaps (from Socratic Gate clarifications not covered in plan)
- [x] [BLAST-RADIUS] Task GAP-1 — Create sample_optimizer_queries.json fixture (completed 2026-05-24)
- [x] [BLAST-RADIUS] Task GAP-2 — Add cancel_event: threading.Event to ParetoOptimizer for graceful abort (completed 2026-05-24, absorbed by Phase 7 + UX HIGH-3)

### Final smoke test (Mo/Di morning)
- [x] Smoke-1 — Full test suite green (~2 min) (completed 2026-05-25 — 343 passed, 1 skipped)
- [x] Smoke-2 — Launch Streamlit UI, navigate all 7 pages (~2 min) (completed 2026-05-25)
- [x] Smoke-3 — Run Prompt-Optimizer against real demo bot (~3 min) (completed 2026-05-25)
- [x] Smoke-4 — Run Tool-Audit against real demo bot (~2 min) (completed 2026-05-25)
- [x] Smoke-5 — Save runs, verify optimization_runs rows in DB (~2 min) (completed 2026-05-25)
- [x] Smoke-6 — Screen-capture clean run as pitch fallback (~2 min) (completed 2026-05-25)

## V0.3 Documentation (completed 2026-05-25)

- [x] DOC-1 — Update README.md with Optimizer section (ParetoOptimizer, PromptEvalHarness, ToolAuditHarness, shrink strategies, CB cost methodology)
- [x] DOC-2 — Add v0.3 optimizer types to README Data Types table (EvalScore, Variant, IterationLog, OptimizationRun, FailureReason, StopReason)
- [x] DOC-3 — Update Known Limitations with v0.3.1 backlog items (S-1 sweep prefix, S-2 variance docstring, runtime tool-selection, LLMLingua-2, real CB telemetry)
- [x] DOC-4 — Verify CHANGELOG.md test count (343 passed, 1 skipped — already correct)
- [x] DOC-5 — Spot-check docstrings for ParetoOptimizer, EvalScore, PromptEvalHarness (all adequate for user-facing)

## V0.3 Known Issues — Non-Blocking v0.3.1 Backlog

- **S-1 (sweep_orphaned_scratch_tasks):** Empty-prefix guard. All callers use default `"eval-opt-"` prefix. Add `if not session_tag_prefix: raise ValueError(...)` in v0.3.1.
- **S-2 (variance docstring):** Clarify `PromptEvalHarness.evaluate()` docstring: variance is "overall" (across all Q×N invocations), not strictly "intra-query". See reviewer W-1 note.
- **Previous reviewer NITs:** `_CostFacade` duplicated in pages 6+7 (DRY violation), `__failed__` sentinel typing, `ParetoOptimizer.harness` typed as `object` not `EvalHarness` protocol. Extract `_CostFacade` to shared module in v0.3.1.
- **Tester LOW gap:** `_failure_reason_from_err_kind` TIMEOUT branch (pareto.py:73) has no explicit test for the `__failed__` sentinel + `"TimeoutError"` path. Covered by integration tests but no unit test. Acceptable for shipping.
- **Pre-existing v0.2 gap:** `judge.py:687` `str(scores.get("reasoning", ""))` latent null-safety bug if API returns `{"reasoning": null}`. Fix deferred to v0.3.1 (outside v0.3 diff).

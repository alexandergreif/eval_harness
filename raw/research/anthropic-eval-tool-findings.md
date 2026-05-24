# Anthropic Eval & Tool Findings — Diff Material for v0.3

**Source posts:**
1. https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents (Evals)
2. https://www.anthropic.com/engineering/writing-tools-for-agents (Tools — note: original URL `/writing-effective-tools-for-agents` 404'd; used canonical URL)

**Spec under review:** `tasks/v0.3-prompt-tool-optimizer-design.md`

Legend:
- CATEGORY: CONTRADICTION (we do opposite) / ADDITION (gap we should fill) / VALIDATION (confirms our design)
- FOR-MO/DI: must (block ship) / nice (do if time) / later (Phase 2+)
- EFFORT: S (≤30 min) / M (½–1 day) / L (>1 day or new module)

---

## Findings table

| # | ONE-LINER | CATEGORY | SPEC SECTION | EFFORT | FOR-MO/DI | WHAT TO CHANGE | EVIDENCE |
|---|---|---|---|---|---|---|---|
| 1 | Grade each rubric dimension with its own isolated LLM judge | ADDITION | §5.3 PromptEvalHarness, DEC-8 | M | nice | Split eval_criteria so each criterion is scored by a separate judge call, then aggregate — don't ask one judge to score N criteria at once | "create clear, structured rubrics to grade each dimension … grade each dimension with an isolated LLM-as-judge rather than using one to grade all dimensions" |
| 2 | Give the judge an "Unknown" escape hatch to curb hallucinated scores | ADDITION | §5.3, §7 Error handling | S | must | When building the JUDGE prompt in PromptEvalHarness, allow the judge to return "Unknown"/abstain; treat as `score=None` and drop from average rather than counting as 0 | "give the LLM a way out, like providing an instruction to return 'Unknown' when it doesn't have enough information" |
| 3 | Calibrate Judge-Bot against human spot-checks before trusting deltas | ADDITION | §8 Testing, §10 Demo | M | nice | Before Mo/Di demo, run 10 baseline-vs-best pairs and have a human (Alex) rate them; compare to Judge-Bot scores; record divergence in `tasks/notes.md` | "LLM-as-judge graders should be closely calibrated with human experts to gain confidence that there is little divergence" |
| 4 | 20–50 real-failure tasks is the right initial eval size | VALIDATION | §5.3 `test_queries ≤ 10`, DEC-2 | S | nice | Raise `max_test_queries` soft-default from 10 toward 20 for production runs; keep 10 for fast demo; document the rationale | "20-50 simple tasks drawn from real failures is a great start" |
| 5 | Reference solutions prove tasks are solvable and graders correct | ADDITION | §8 Testing, §5.3 | M | nice | For each test_query in a saved suite, store an optional `expected_response_sketch` field; surface mismatch as a sanity warning in the UI | "create a reference solution: a known working output that passes all graders … proves that the task is solvable and verifies graders are correctly configured" |
| 6 | A 0% pass rate signals a broken eval, not an incapable agent | ADDITION | §7 Error handling | S | must | If baseline scores 0 on ALL queries, abort the run with reason `eval_likely_broken` instead of optimizing toward noise | "a 0% pass rate across many trials … is most often a signal of a broken task, not an incapable agent" |
| 7 | Test both positive AND negative cases — avoid one-sided eval | ADDITION | §5.3 test_queries | S | must | Require user to enter at least one "should-not-do" / refusal-style query in the form, or warn in UI | "Test both the cases where a behavior _should_ occur and where it _shouldn't_. One-sided evals create one-sided optimization" |
| 8 | Source test queries from real failures (bug tracker / support queue) | ADDITION | §5.3, §10 Demo | S | must | UI textarea for test_queries should prompt "paste real user queries that have failed" rather than synthetic examples; demo script must use real Slack-thread queries | "Begin with the manual checks … bug tracker and support queue" |
| 9 | Read transcripts of many trials — graders need verification | ADDITION | §5.7 UI page 6 | S | must | History table must allow click-through to the raw AUT response per query per variant, not just scores; transcripts are how you verify the harness | "You won't know if your graders are working well unless you read the transcripts and grades from many trials" |
| 10 | Failures should look fair — agent failures vs. eval failures must be distinguishable | ADDITION | §7 Error handling, §5.7 UI | S | must | Distinguish in IterationLog: `failure_reason ∈ {agent_low_quality, judge_unknown, network, timeout, bad_spec}`; render with distinct icons | "Failures should seem fair: it's clear what the agent got wrong and why" |
| 11 | Grading bugs are common even on sophisticated teams — guard against rigid matching | VALIDATION | §5.3 fidelity scoring | S | must | Tool-Audit fidelity judge must NOT do exact string match on intent extraction; use semantic equivalence prompt with explicit examples of acceptable rewordings | "rigid grading that penalized '96.12' when expecting '96.124991…'" |
| 12 | Eval saturation hides real improvement at the top of the curve | ADDITION | §5.1 convergence | S | nice | Log a warning in OptimizationRun when baseline_score ≥ 0.95 — improvements may be noise; suggest tightening threshold instead | "As evals approach saturation, progress will also slow … large capability improvements appear as small increases in scores" |
| 13 | Build partial-credit grading into multi-component tasks | ADDITION | §5.3 PromptEvalHarness | M | later | Allow eval_criteria to be weighted; aggregate is weighted mean instead of unweighted mean | "For tasks with multiple components, build in partial credit" |
| 14 | Each trial needs an isolated environment — no shared state | VALIDATION | DEC-9 scratch agent-task | S | nice | Already met: scratch_task_id per variant + finally-cleanup is exactly the recipe; document this in the spec as an explicit "isolation guarantee" | "Each trial should be 'isolated' by starting from a clean environment" |
| 15 | Shared state can artificially INFLATE scores (e.g., Claude reading git history) | ADDITION | DEC-9 cleanup, §13 Risks | S | must | atexit-sweep must also clean orphaned scratch agent-tasks between *runs* (not just within one run) — otherwise variant N+1 may inherit context from variant N if API caches | "Claude gaining an unfair advantage on some tasks by examining the git history from previous trials" |
| 16 | Don't grade rigid tool-call sequences — agents find valid alternates | VALIDATION | DEC-4 (no runtime check in v0.3) | — | — | Our DEC-4 (audit-mode only, no runtime tool-selection check) is the right call; Phase-2 runtime check should use outcome verification, not sequence matching | "checking … sequence of tool calls in the right order … too rigid and results in overly brittle tests" |
| 17 | Use unambiguous parameter names (e.g., `user_id` not `user`) for tool descriptions | ADDITION | §5.3 ToolAuditHarness | S | must | Add a "parameter-name clarity" check to ToolAuditHarness: flag tools whose param names are bare nouns like `user`, `id`, `data` | "Input parameters should be unambiguously named: instead of `user`, try `user_id`" |
| 18 | Namespace tools with prefixes (`asana_search`, `jira_search`) | ADDITION | §5.7 page 7 | S | nice | Tool-Audit should report when two tools share a verb without a service prefix (collision risk) — surface as a warning row | "Namespacing tools by service … can help agents select the right tools" |
| 19 | Tool eval prompts must be realistic, multi-step, not sandbox-toy | CONTRADICTION | §5.3 ToolAuditHarness (fidelity only, no runtime) | M | later | Phase-2 runtime tool eval must use multi-step real-data prompts ("Schedule a meeting with Jane next week, attach notes, reserve room"), not single-call probes | "Strong evaluation tasks might require multiple tool calls—potentially dozens" |
| 20 | Collect tool-use metrics: runtime, token-count, error-rate, redundant calls | ADDITION | §5.3 ToolAuditHarness | M | later | Add Phase-2 metrics dimension to OptimizationRun: per-variant `tool_call_count`, `redundant_call_count`, `tool_error_count`; for v0.3 stub the field | "metrics … total runtime, the total number of tool calls, total token consumption, and tool errors" |
| 21 | Resolve UUIDs to semantic names — drops token waste AND boosts accuracy | ADDITION | §5.3 ToolAuditHarness | S | nice | Add a deterministic shrink strategy for tool descriptions that flags `uuid`-like fields in example responses and suggests semantic replacements | "Resolving arbitrary alphanumeric UUIDs to more semantically meaningful … language … significantly improves Claude's precision" |
| 22 | Token-limit tool responses (25k default for Claude Code) | ADDITION | §5.4 CostEstimator, §5.7 page 7 | S | later | Tool-Audit should warn when a tool's documented max-response could exceed 25k tokens; suggest pagination/filter parameters | "restrict tool responses to 25,000 tokens by default" |
| 23 | Prefer consolidated tools (`schedule_event`) over wrappers (`list_users` + `list_events` + `create_event`) | ADDITION | §5.7 page 7 Tool-Audit | M | later | Phase-2: add a "tool consolidation suggester" that detects N tools sharing prefix and proposes a merged surface; v0.3 just flags the pattern | "tools that merely wrap existing … API endpoints—whether or not the tools are appropriate for agents" |
| 24 | Avoid `list_*` tools that waste context with irrelevant data | ADDITION | §5.7 page 7 | S | nice | Add a static check: tool name starts with `list_` → flag with "consider `search_*` instead" suggestion | "expose `search_contacts` or `message_contact`" rather than `list_contacts` |
| 25 | Don't optimize against synthetic queries — use real-world data sources | CONTRADICTION | §5.3, DEC-2 | S | must | DEC-2 user-supplied queries is correct; UI must label this clearly and BLOCK loading the lorem-ipsum example set we have today | "Prompts should be inspired by real-world uses and be based on realistic data sources" |
| 26 | Run held-out tests to confirm no overfitting to optimizer's training set | ADDITION | §5.1, §5.7 | M | nice | Split test_queries into `train` (used by optimizer) and `holdout` (only scored on final best); UI shows both numbers; if holdout drops >10% vs. train, flag overfitting | "held-out test sets to ensure we did not overfit to our 'training' evaluations" |
| 27 | Instruct judge to output reasoning + feedback before its score | ADDITION | §5.3 PromptEvalHarness | S | must | Update Judge-Bot system prompt template to require `<reasoning>` and `<feedback>` blocks BEFORE the numeric score block; surface these in the UI transcript drilldown | "Instructing agents to output these _before_ tool call and response blocks may increase LLMs' effective intelligence by triggering chain-of-thought" |
| 28 | Make graders resistant to bypasses — agent shouldn't be able to game the score | ADDITION | §5.3 fidelity scoring | M | must | Pareto loop currently rewards shortest text passing threshold — fidelity judge MUST reject "stub" tool descriptions like "does X" that technically pass; add a minimum-information-density check (≥ K distinct content tokens vs. original) | "Make your graders resistant to bypasses or hacks" |
| 29 | Pass@k vs pass^k matters — single-sample scores hide variance | ADDITION | §5.1 baseline measurement | M | nice | Run baseline N=3 times before iter 1 begins; report variance; if std-dev > 0.1 then either widen test_queries or raise concurrency | "If your agent has a 75% per-trial success rate and you run 3 trials, the probability of passing all three is (0.75)³ ≈ 42%" |
| 30 | Conversational evals need a *second* LLM to simulate the user | ADDITION | §5.3 PromptEvalHarness | L | later | Phase-2: for multi-turn prompt optimization, add a `SimulatedUserHarness` that drives a multi-turn conversation via a second Haiku instance | "they often require a second LLM to simulate the user" |
| 31 | Token vs. latency trade-off is its own Pareto axis | ADDITION | §5.1 Pareto axes | M | later | Phase-2: extend Pareto front from (quality, CB-cost) to (quality, CB-cost, latency); v0.3 just records `iteration_wall_time_s` per variant | "Browser use agents require a balance between token efficiency and latency" |
| 32 | Evals are a living artifact requiring clear ownership and maintenance | VALIDATION | §10 Demo, README | S | nice | README "Optimizer" section must include a "Maintaining your eval suite" subsection; remind that test_queries decay as bots evolve | "An eval suite is a living artifact that needs ongoing attention and clear ownership" |
| 33 | Use simple `while`-loop agentic harness — don't over-frameworkize | VALIDATION | §4.2 module structure | — | — | Our `ParetoOptimizer.optimize()` is exactly this pattern; no change needed | "simple agentic loops (`while`-loops wrapping alternating LLM API and tool calls)" |
| 34 | Make implicit context in tool descriptions explicit ("describe it to a new hire") | VALIDATION | §5.3 ToolAuditHarness fidelity prompt | S | must | Fidelity judge prompt should explicitly use the "new hire" framing: "would a new engineer with no context still know how/when to call this tool from the candidate description alone?" | "Think of descriptions as you would describe your tool to a new hire" |
| 35 | Eval scoring axes used by Anthropic: end-state outcome, transcript constraints, LLM rubric | ADDITION | §5.1, §5.3 | M | nice | Extend Variant tuple from (score, cost) to record three sub-axes: `outcome_score`, `constraint_score`, `rubric_score`; aggregate is min() or weighted mean | "is the ticket resolved (state check), did it finish in <10 turns (transcript constraint), and was the tone appropriate (LLM rubric)?" |
| 36 | Regression evals: ~100% expected. Capability evals: low pass rate expected. Two different suites. | ADDITION | §8 Testing | S | nice | Document in spec that v0.3 optimizer runs on capability suites only; regression suite (=stays-the-same) is Phase-2 | "Regression evals … should have a nearly 100% pass rate" vs. "Capability or 'quality' evals … should start at a low pass rate" |
| 37 | Use enum `response_format` parameter on tools to let agent pick concise vs. detailed | ADDITION | §5.7 page 7 audit suggestions | S | later | Tool-Audit should propose adding a `response_format: "concise"|"detailed"` parameter as a deterministic shrink strategy for verbose tool outputs | "simple `response_format` enum parameter" — example showed 206→72 token reduction |
| 38 | Detect when descriptions cause hallucinations (e.g., Claude appended "2025" to query) | ADDITION | §5.3 ToolAuditHarness | M | later | Phase-2 runtime tool check: log query parameters Claude sends; if frequency of hallucinated additions > threshold, flag the description as ambiguous | "Claude was needlessly appending `2025` to the tool's `query` parameter" |

---

## Quick wins for Mo/Di (≤2h total)

These are the "must" items with S effort that materially harden the demo:

- #2 Judge "Unknown" escape hatch — 15 min in Judge-Bot prompt template
- #6 Abort on baseline=0 (broken-eval guard) — 15 min in ParetoOptimizer
- #7 Require negative-case query — 10 min UI validation
- #8 Real-failure framing in UI labels — 10 min
- #9 Transcript drill-down in history table — 30 min Streamlit
- #10 Distinguish failure_reason in IterationLog — 20 min
- #11 Semantic-equivalence prompt for fidelity judge — 15 min
- #15 atexit-sweep between runs (not just within) — 20 min
- #17 Bare-noun param-name flag in Tool-Audit — 15 min
- #25 Block lorem-ipsum default queries — 5 min
- #27 Judge reasoning-before-score — 10 min in Judge-Bot prompt
- #34 "New hire" framing in fidelity prompt — 5 min

---

## Phase-2 backlog (informational)

- #1 Per-dimension judges
- #3 Human calibration of Judge-Bot
- #13 Weighted partial credit
- #20 Tool-use metrics (runtime, redundant calls, errors)
- #23 Tool consolidation suggester
- #26 Train/holdout split
- #29 Variance estimation (pass^k)
- #30 SimulatedUserHarness for multi-turn
- #31 Latency as 3rd Pareto axis
- #35 Three-sub-axis scoring (outcome + constraint + rubric)
- #38 Hallucinated-parameter detector

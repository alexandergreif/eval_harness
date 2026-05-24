# Harness Engineering — Master Research Aggregate

**Purpose:** Single consolidation point of every external source we ingested for the v0.3 Prompt & Tool-Description Optimizer. Each finding maps to a specific Spec section, classified Must / Nice / Reject for the Mo/Di pitch. Detailed evidence lives in the per-source files; this file is the index + decision layer.

**Built:** 2026-05-24
**Sources consulted:** 7 written + 1 video (1 video unavailable; written equivalent recovered)
**Spec:** [`tasks/v0.3-prompt-tool-optimizer-design.md`](../../tasks/v0.3-prompt-tool-optimizer-design.md)
**Plan:** [`tasks/v0.3-implementation-plan.md`](../../tasks/v0.3-implementation-plan.md)

---

## 1. Source inventory

| # | Source | File on disk | Notes |
|---|--------|--------------|-------|
| 1 | Slack thread — Eberspächer CB-burn (original motivation) | `slack_thread.md` | Chris Nißle ask: prompt + tool-desc loop |
| 2 | OpenAI talk — Ryan Laapo, harness engineering | `openai-harness-transcript.txt` (43 K) + `openai-harness-findings.md` | Talk about harness for *agents-doing-code*, not evals; useful by analogy |
| 3 | Anthropic blog — Harness Design for Long-Running Apps | `anthropic-harness-design-blog.md` | 20 recommendations distilled |
| 4 | Anthropic blog — Demystifying Evals for AI Agents + Writing Tools for Agents | `anthropic-eval-tool-findings.md` | 38 findings; direct match for our domain |
| 5 | Anthropic video — "Building the best agentic analytics harness" (Omni / Chris Merrick) | *no captions exist* — replaced by Omni's own blog | See #6 |
| 6 | Omni Analytics blog — "Building Omni's architecture for agentic analytics" | `omni-analytics-findings.md` | Written counterpart to the K4 video |
| 7 | Inspect AI / Inspect Evals — UK AISI eval harness | `inspect-ai-conventions.md` | API-convention research, partial-alignment recommendation |
| 8 | LLMLingua / LLMLingua-2 — Microsoft prompt compression | `llmlingua-integration.md` | DEFER to Phase 2 |
| 9 | `awesome-harness-engineering` repo | `../../../awesome-harness-engineering/` (sibling clone) | Curated reading list (Foundations, Primitives, References) for post-Mo/Di wiki promotion |
| 10 | Botticelli platform (CB-rate source of truth) | `../../../botticelli/packages/blocky/src/api/compute_block/contants.py` | Used in Spec §5.4 |

---

## 2. Consolidated decision table — Must / Nice / Reject

Every row traces to a finding in a source file (column "Evidence"). Effort: XS (<30 min), S (30 min–2 h), M (2 h–½ day), L (½ day +).

### MUST — ship in v0.3 Mo/Di

| ID | Change | Spec § | Source | Effort | Why must |
|----|--------|--------|--------|--------|----------|
| **M1** | Introduce `EvalScore` dataclass as harness return type, mirroring `inspect_ai.scorer.Score` field names (`value`, `answer`, `explanation`, `metadata`). Add `cb_cost` as our domain extension. Pareto sort key unchanged. Log as **DEC-10**. | §5.3, §11 | #7 Inspect AI | S | Future-proofs us against an industry standard without committing now. ~2 LOC in `ParetoOptimizer`. |
| **M2** | Judge-Bot **abstain pattern** — allow `score = "Unknown"`, treat as *None-drop*, not 0. Require `<reasoning>` + `<feedback>` blocks **before** the score field in the JUDGE_SYSTEM_PROMPT. | §5.3, judge prompt | #4 Anthropic Evals | S | Hallucinated 0s currently drag the mean. Reasoning-first is Anthropic's published anti-collapse pattern. |
| **M3** | ToolAudit **minimum-information-density check** — candidate must contain at least the same set of *content-bearing tokens* as the original (drop articles, conjunctions). Prevents empty-string from gaming shortness. | §5.3 ToolAuditHarness | #4 Anthropic Tools | S | Without this the Pareto front trivially picks `""`. |
| **M4** | **Broken-eval guard** — if baseline scores 0 on *all* test queries, abort with `reason=eval_likely_broken`. New `StopReason` enum value. | §5.1 ParetoOptimizer, types | #4 Anthropic Evals | S | Anthropic: "0% is almost always broken eval, not bad agent." Prevents silent garbage runs. |
| **M5** | **Failure-reason enum** on `IterationLog.failures` — replace string tag with `Enum{agent_low_quality, judge_unknown, network, timeout, bad_spec}`. UI surfaces this distinction. | §5.1 types, §5.7 UI | #4 Anthropic Evals | XS | Tells the demo audience *what* failed, separates harness-bug from agent-fail. |
| **M6** | **Atexit sweep extension** — clean orphaned scratch agent-tasks not only on UI crash but also between runs at process start. Session-UUID-tagged. | §5.6 BlockbrainClient, §13 risks | #4 Anthropic Evals | S | Anthropic warning: Claude has gained unfair advantage from leftover state between runs. |
| **M7** | **Test-query UI guardrails** — placeholder text "paste real production failures"; *require* ≥1 refusal/negative query; remove any lorem-ipsum default examples. | §5.7 page 6 | #4 Anthropic Evals | XS | Defensible source for the queries when Antonius/Chris asks. |
| **M8** | **Token-variance reporting** — run each test query N=3× (configurable), report std-dev of CB-cost. Surface as "stability" metric in UI alongside savings. | §5.3, §5.7, §10 demo | #2 OpenAI Ryan Laapo | S | "Same quality, fewer tokens, AND predictable spend" — pitch multiplier. |
| **M9** | **Few-shot evaluator calibration** — embed 2–3 hand-graded examples with score breakdowns directly in JUDGE_SYSTEM_PROMPT. | §5.3 judge prompt | #3 Anthropic Long-Running | S | Reduces score drift between runs; cited Anthropic technique. |

**Must-have budget: ~6 h cumulative.** Fits in the buffer between code-complete (target end of Mo) and pitch (Di).

### NICE — ship if time permits

| ID | Change | Spec § | Source | Effort | Note |
|----|--------|--------|--------|--------|------|
| N1 | **Sandbox / Review / Auto autonomy dial** in UI — same execution-modes pattern Omni's modeling agent ships with. | §5.7 UI | #6 Omni | M | Maps cleanly to: dry-run / approve-each-iter / fire-and-forget. Strong governance story for the pitch. |
| N2 | `OPTIMIZER_AGENT.md` operating contract file — declare what the optimizer agent is allowed to do, what budgets, what stop conditions. Phase-2 prep but cheap to draft now. | new doc | #6 Omni S7 pattern | S | Sets up the C-approach autonomous variant. |
| N3 | **Pivot decision per iteration** — explicitly log "kept direction" vs "would pivot" decisions in `IterationLog`, even though Pareto-B already does this structurally. | §5.1 types | #3 Anthropic | XS | Pitch-narrative; no algorithmic change. |
| N4 | Pareto chart secondary axis — also plot variance as size/opacity, not only score on Y. | §5.7 widgets | #2 OpenAI | S | Visual reinforcement of M8. |

### REJECT / DEFER to Phase 2+

| ID | Change rejected for v0.3 | Source | Why not now |
|----|--------------------------|--------|-------------|
| R1 | Full **Inspect AI** adoption (Task/Solver/Scorer) | #7 | Async refactor + dual persistence; wrong fight for 2-3 day ship. Partial alignment (M1) preserves option. |
| R2 | **LLMLingua-2** as additional ShrinkStrategy | #8 | 560 MB HF model download risks bricking live demo if network hiccups. Confirmed risk; existing 5 strategies meet ≥30 % CB target. Phase-2 roadmap slide material. |
| R3 | **Approach-C** autonomous optimizer agent | (decided in original brainstorm) | Was already Phase-2 per Spec §12. Reconfirmed. |
| R4 | **Runtime tool-selection accuracy check** | (decided in original brainstorm; reinforced by #4) | Requires bot-cloning; Phase-2 per Spec §3.2. |
| R5 | **Multi-turn just-in-time feedback** loop | #2 OpenAI #3 | Pairs with R3; Phase-2. |
| R6 | **Per-dimension judges** (one Judge per criterion) | #4 Anthropic | Combinatorial cost explosion at this stage. |
| R7 | **Latency axis** on Pareto front | #4 Anthropic | We optimize CB cost, not wall-clock. Out of scope. |
| R8 | **Holdout split** for test queries | #4 Anthropic | Requires test-query corpus size we don't have for v0.3. Phase-2. |

---

## 3. Pitch framing — citations for Mo/Di deck

| Slide-line use | Citation |
|----------------|----------|
| "Pattern industry-proven: separate generation from evaluation" | Anthropic Engineering, *Harness Design for Long-Running Apps*, #2 |
| "Pattern industry-proven: scratch-task in `finally:`" | OpenAI talk — Ryan Laapo, harness engineering |
| "Pattern industry-proven: API-shape compatible with UK AISI Inspect" | Inspect AI / Inspect Evals (UK Government BEIS) |
| "Omni built this for **Quality + Governance**. We build it for **Cost** — the dimension currently unaddressed in the agentic-analytics space." | Omni Analytics — *Building Omni's architecture for agentic analytics* |
| "LLMLingua-2 (Microsoft Research) is on the Phase-2 roadmap as an additional Pareto-front hammer." | arXiv 2403.12968 |
| "Token *variance* matters as much as token *count* for predictable spend." | OpenAI talk — Ryan Laapo |

The framing line for the opening: **"Eberspächer's complaint is that CB burn is unmeasurable and uncontrollable. v0.3 makes it both."**

---

## 4. Budget reconciliation

Original plan: ~3 days (Mo/Di crunch).
New must-have additions (M1-M9): ~6 h cumulative.
Net impact: still fits inside Mo/Di if nice-to-haves are deferred. Specifically:

- M1 (`EvalScore`) — slot into Phase 7 (Pareto loop) as a 2-line refactor before the first commit.
- M2/M3/M9 (judge prompt) — slot into Phase 6 (harness) test-first.
- M4/M5/M6 — slot into Phase 7 (Pareto loop) as the failure-handling sub-tasks.
- M7 — slot into Phase 10 (UI page 6).
- M8 — slot into Phase 6 (harness) as a wrapping decorator over `evaluate()`.

**Risk:** if any single must-have item over-runs by >50 %, drop N1-N4 entirely and ship.

---

## 5. Phase-2 backlog (durable, post-Mo/Di)

- **C-approach autonomous optimizer agent** (was always Phase-2)
- **Runtime tool-selection check** (was always Phase-2)
- **LLMLingua-2 ShrinkStrategy** (R2) — full integration with the 560 MB caveat handled
- **Full Inspect AI Task/Solver/Scorer adoption** (R1) — once Mo/Di pressure off
- **Per-dimension judges, latency axis, holdout split** (R6–R8)
- **Multi-turn JIT feedback** (R5) — pairs with C-approach
- **Omni Sandbox/Review/Auto autonomy dial** (N1 if not done now)
- **OPTIMIZER_AGENT.md contract** (N2 if not done now)
- **Real CB telemetry adapter via Blockbrain Analytics API** (was already Phase-3 per Spec)

---

## 6. Next steps

1. Append a decision block to `tasks/notes.md` pointing here.
2. Patch `tasks/v0.3-prompt-tool-optimizer-design.md` with DEC-10 + the §3 scope additions (M1-M9 lifted into §3.1).
3. Patch `tasks/v0.3-implementation-plan.md` with new sub-tasks inserted in the existing phases (M1-M9).
4. Hand off to `superpowers:executing-plans`.
5. **Post-Mo/Di**: `/wiki intake` per external source, `/wiki compile` for our own distilled lessons, per CLAUDE.md Wiki-First Protocol.

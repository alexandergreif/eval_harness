# Findings — OpenAI Harness Engineering (Ryan Laapo)

Source: `raw/research/openai-harness-transcript.txt` (43k chars)
Synthesized: 2026-05-24 via Explore subagent
Spec/Plan referenced: `tasks/v0.3-prompt-tool-optimizer-design.md`, `tasks/v0.3-implementation-plan.md`

> **Caveat (added during consolidation):** Ryan's talk title is "harness engineering" but his actual subject is *the harness for agents doing software engineering*, not eval harnesses for prompts. Several findings below are useful analogues, but they are extrapolations, not direct prescriptions. Treat as inspiration; weigh accordingly.

## Summary table

| # | Finding | Type | Spec § | Effort | For Mo/Di? |
|---|---------|------|--------|--------|------------|
| 1 | Structural lints enforce invariants | ADDITION | 4.3 | M | no (phase 2) |
| 2 | Scratch-agent-task in `finally:` | VALIDATION | DEC-9, 5.6 | — | pitch citation |
| 3 | Just-in-time instruction surfacing | ADDITION | 5.1 | M | no (phase 2) |
| 4 | Repo structure as implicit prompts | CONTRADICTION (partial) | 5.1, 5.3 | M | partial — strengthens phase-2 case |
| 5 | Review agents as harness refinement | VALIDATION | intro | — | pitch citation |
| 6 | Predict token *variance*, not just count | ADDITION | 5.4, 9 | S | **MUST** |
| 7 | Runbook-driven agent training | ADDITION | 5.1 | L | no (Eberspächer follow-up only) |

## Details

### #1 — Lint rules for structural constraints (ADDITION, Phase 2)
Ryan: each PNPM package had custom lint rules enforcing invariants ("a bunch of little pseudo linter source code verification things"). Analogue for us: a code-structure check on the generated *bot output*, separate from the Judge-Bot quality score. Not actionable for prompt-shrink optimization.

### #2 — Scratch-pattern in `finally:` (VALIDATION) ⭐
Ryan: harness creates temporary agent-task objects, cleans up in `finally:`. Exact match for our DEC-9 + `PromptEvalHarness.evaluate` flow. **Use as pitch citation**: "industry pattern from OpenAI's harness engineering, applied to Blockbrain bots."

### #3 — Just-in-time instruction surfacing (ADDITION, Phase 2)
Ryan: let the agent "cook" first, surface lint/test requirements only at lint/test time. Analogue: in the Approach-C autonomous optimizer, the harness should give *specific* fidelity feedback per failed variant ("you dropped the retry-handler clause"), and the shrink strategies consume that feedback for the next attempt. Multi-turn loop, not single-shot scoring. Phase 2.

### #4 — Repo structure as implicit prompts (CONTRADICTION, partial)
Ryan: "code in the file system is also text which means it's effectively prompts". He uses repo structure (750 packages) to shape what the agent sees as context. Analogue: tool descriptions are *not just isolated text* — they're context the bot reads when picking tools. Reinforces our deferred decision (§3.2) that **the real tool-description eval requires runtime tool-selection checks**, not just static fidelity. Strengthens the phase-2 plan; doesn't change v0.3 scope.

### #5 — Reviewer agents as harness refinement (VALIDATION)
Ryan: bucketed PR-review failures into personas, spun up reviewer agents triggered on every push. Same shape as our Pareto loop (repeated variants vs acceptance criteria). **Use as pitch citation**: "Our optimizer is to prompts what OpenAI's reviewer agents are to PRs."

### #6 — Predict token variance, not just count (ADDITION) ⭐ MUST-HAVE
Ryan: "make the tokens required to do the job easy to predict". Insight: shrinking a prompt is valuable not only because of fewer tokens, but because *consistent* tokens make agents more predictable. **Actionable for v0.3 with small effort:**

- Add to `PromptEvalHarness.evaluate`: run each test query N=3 times (configurable, default 3), capture the std-dev of CB-cost across runs.
- Surface in `OptimizationRun` as `cost_variance_baseline` and `cost_variance_best`.
- Add to the UI: a "Stability" metric next to "Savings" — *X% lower cost AND Y% lower variance*.
- Pitch line: "Same quality, fewer tokens, AND predictable spend."

Cost: +2x harness latency. With 2-3 test queries × 3 runs, still tractable.

### #7 — Runbook-driven agent training (ADDITION, Eberspächer-pitch-only)
Ryan: persona-oriented documentation as durable leverage; agents consume runbooks as context. Analogue: for the Eberspächer follow-up, propose not just prompt shrinks but a *runbook audit* — what reliability docs the bot reads, can they be shortened or removed? Doesn't fit in v0.3 product; goes in the customer-facing proposal.

## Recommendation distilled

- **In v0.3 (must):** finding #6 only. Effort S, big pitch payoff.
- **Pitch citations (no code):** #2, #5.
- **Phase 2 roadmap entries:** #1, #3, #4, #7.

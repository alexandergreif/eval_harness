# Findings — Anthropic Engineering: Harness Design for Long-Running Apps

Source: <https://www.anthropic.com/engineering/harness-design-long-running-apps>
Fetched: 2026-05-24 via WebFetch
Method: full-page extraction with LLM distillation prompt

## 20 actionable recommendations (verbatim extraction)

| # | Recommendation | Evidence (paraphrase or quote) |
|---|---|---|
| 1 | Use context resets over compaction for long tasks | "Context resets … clearing the context window entirely and starting a fresh agent, combined with a structured handoff that carries the previous agent's state and the next steps — addresses both these issues" |
| 2 | Separate generation from evaluation to improve self-judgment | "Separating the agent doing the work from the agent judging it proves to be a strong lever" |
| 3 | Convert subjective criteria into concrete scoring dimensions | Transform vague goals like "is this beautiful?" into "gradable terms" (design quality, originality, craft, functionality) |
| 4 | Use few-shot examples to calibrate evaluator consistency | "I calibrated the evaluator using few-shot examples with detailed score breakdowns. This ensured the evaluator's judgment aligned with my preferences, and reduced score drift across iterations." |
| 5 | Implement multi-agent task decomposition with specialized roles | Deploy planner / generator / evaluator personas, each handling specific failure modes |
| 6 | Create contracts between agents before implementation begins | Generator + evaluator "negotiate a sprint contract: agreeing on what 'done' looked like for that chunk of work before any code was written" |
| 7 | Use file-based communication for context handoff between agents | "Communication was handled via files: one agent would write a file, another agent would read it" |
| 8 | Test evaluators through realistic use cases and logs | "The tuning loop was to read the evaluator's logs, find examples where its judgment diverged from mine, and update the QA's prompt to solve for those issues" |
| 9 | Weight evaluation criteria based on model baseline performance | Emphasize criteria where the model struggles naturally, not areas where it excels by default |
| 10 | Use live application interaction during evaluation | Give evaluators tool access to "interact with the live page directly before scoring each criterion" — not static outputs |
| 11 | Implement iterative feedback loops with strategic pivot options | "Make a strategic decision after each evaluation: refine the current direction if scores were trending well, or pivot to an entirely different aesthetic if the approach wasn't working" |
| 12 | Strip unnecessary harness components when upgrading models | "Every component in a harness encodes an assumption about what the model can't do on its own, and those assumptions are worth stress testing" |
| 13 | Retest harness designs with each new model release | "It is generally good practice to re-examine a harness, stripping away pieces that are no longer load-bearing to performance" |
| 14 | Scope evaluator involvement based on task difficulty | "The evaluator is not a fixed yes-or-no decision. It is worth the cost when the task sits beyond what the current model does reliably solo" |
| 15 | Have agents spec work before implementation | Planner is "ambitious about scope and stays focused on product context and high-level technical design rather than detailed technical implementation" |
| 16 | Use high-level specs with gap-bridging contracts | Initial spec intentionally high-level; agent-negotiated contracts "bridge the gap between user stories and testable implementation" |
| 17 | Prompt evaluators to identify specific, actionable bugs | Findings should be "specific enough to act on without extra investigation," including code locations + repro steps |
| 18 | Avoid premature implementation detail specification | "If the planner tried to specify granular technical details upfront and got something wrong, the errors in the spec would cascade into the downstream implementation" |
| 19 | Expect and budget for iterative evaluation rounds | Plan for multiple eval-and-fix cycles; example saw three QA rounds catching distinct gaps at different depth levels |
| 20 | Integrate agent-driven features into application specs from the start | "Weave AI features into the product specs" to create cohesive AI-augmented UX |

## Initial mapping to our v0.3 spec

(Refined further in the master aggregate once all research agents return.)

| Finding | Spec section | Category | Note |
|---|---|---|---|
| #2 generation/evaluation separation | §5.3 (PromptEvalHarness) | VALIDATION | Pitch citation: we already do this — AUT generates, Judge evaluates |
| #3 concrete scoring dimensions | §5.3 | VALIDATION | We already use accuracy/consistency/task_success/hallucination_risk |
| #4 few-shot calibration of evaluator | §5.3 + JUDGE_SYSTEM_PROMPT (v0.2) | **ADDITION** | Effort S; significant quality lift for the Judge-Bot. Candidate for v0.3 |
| #6 sprint contract between agents | §5.1 + §5.3 | ADDITION (Phase 2) | Maps to Approach C autonomous optimizer agent |
| #8 read evaluator logs to find divergence | operational | nice-to-have | Add as Mo/Di-morning checklist item |
| #10 live-app interaction during eval | §5.3 | VALIDATION | Our scratch-agent-task pattern does this — variant prompts execute live against the bot |
| #11 strategic pivot after evaluation | §5.1 (ParetoOptimizer loop) | VALIDATION | Pareto B picks new direction per iter; aligns naturally |
| #12-13 strip pieces as models improve | meta-design | nice-to-have | Document in README "harness lifecycle" section |
| #14 evaluator cost ∝ task difficulty | §9 (cost guardrails) | nice-to-have | cb_budget already gates this implicitly |
| #19 budget for iterative rounds | §5.1 (max_iter) + §9 (cb_budget) | VALIDATION | We model exactly this |

## Headline candidates for v0.3 from this blog

1. **Few-shot evaluator calibration** (#4) — concrete and small. Effort S, high quality lift.
2. **Pivot decisions per iteration** (#11) — strengthens our Pareto narrative, no code change.

## Caveat

This blog is about a long-running creative-app development context (multi-session UI building), not pure prompt-optimization. Recommendations are excellent harness-design heuristics but require translation. The 6 marked ADDITION/nice-to-have items above are the ones that translate cleanly.

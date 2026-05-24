# Research Sources Inventory — v0.3 Harness Engineering Intake

Live tracker. Updated 2026-05-24 as sources arrive.
Will be folded into `harness-engineering-aggregate.md` once all research agents complete.

## On disk

| # | Source | Path | Type | Status |
|---|--------|------|------|--------|
| 1 | Slack thread (Eberspächer CB-burn) | `raw/research/slack_thread.md` | Original motivation | ✅ existing |
| 2 | OpenAI talk — Ryan Laapo on harness engineering | `raw/research/openai-harness-transcript.txt` | YouTube transcript (43 K chars) | ✅ fetched |
| 3 | OpenAI findings (synthesis) | `raw/research/openai-harness-findings.md` | Distilled findings + spec map | ✅ written |
| 4 | Anthropic harness video — "Building the best agentic analytics harness" (K4-flzsPraE) | `raw/research/anthropic-harness-transcript.txt` | Placeholder; **no captions available** | ⚠️ tools exhausted, user attempting manual route |
| 5 | Anthropic blog: Harness Design for Long-Running Apps | `raw/research/anthropic-harness-design-blog.md` | WebFetch distillation, 20 findings | ✅ written |
| 6 | `awesome-harness-engineering` repo (curated reading list) | `../awesome-harness-engineering/` | Local clone, 511-line README with link inventory | ✅ cloned |
| 7 | Botticelli CB rate table | `../botticelli/packages/blocky/src/api/compute_block/contants.py` | Source of truth for CB pricing | ✅ used in §5.4 of spec |

## In flight (background research agents)

| # | Source / topic | Output path | Agent state |
|---|----------------|-------------|-------------|
| 8 | Anthropic blog: Demystifying Evals for AI Agents | `raw/research/anthropic-eval-tool-findings.md` | ⏳ running (Task #12) |
| 9 | Anthropic blog: Writing Effective Tools for Agents | (same file as #8) | ⏳ running (Task #12) |
| 10 | Omni Analytics harness supplementary content (blog posts, podcasts, slides) | `raw/research/omni-analytics-findings.md` | ⏳ running (Task #13) |
| 11 | LLMLingua / LLMLingua-2 prompt-compression integration assessment | `raw/research/llmlingua-integration.md` | ⏳ running (Task #14) |
| 12 | Inspect AI / Inspect Evals API conventions | `raw/research/inspect-ai-conventions.md` | ⏳ running (Task #15) |

## Not yet planned

| Topic | Justification | When |
|-------|---------------|------|
| Anthropic "Demystifying Evals" deep-dive (case studies) | If #8 is light, fetch full PDF/whitepaper | Optional add |
| LightEval / lm-evaluation-harness API conventions | Backup if Inspect doesn't fit | If #12 says reject Inspect |
| Martin Fowler — Harness Engineering (Birgitta Böckeler synthesis) | Cited in awesome-harness README; conceptual map of the discipline | Add if there's air post-aggregate |
| Microsoft Azure SRE Agent harness (data-backed production case) | Cited in awesome-harness; very long-running production harness | Mo/Di nice-to-have |

## How sources map to our spec

| Spec section | Sources backing it |
|--------------|--------------------|
| §5.1 ParetoOptimizer | #2, #3, #5 (#11 pivot), pending #8 |
| §5.2 ShrinkStrategy | #5 (#11 pivot), pending #11 (LLMLingua) |
| §5.3 EvalHarness | #5 (#2 separation, #4 few-shot, #10 live interaction), pending #8 (eval design patterns), pending #12 (Inspect alignment) |
| §5.4 CostEstimator | #7 (Botticelli table) |
| §5.6 BlockbrainClient extensions / DEC-9 scratch-agent-task | #3 (#2 OpenAI scratch pattern in `finally:`), #5 (#10 live evaluation) |
| §9 Cost guardrails | #5 (#14, #19), #3 (#6 token variance) |
| Demo storyline (§10) | All sources (pitch citations) |

## Wiki promotion plan (post-Mo/Di)

Once we have stable patterns from all sources, promote to wiki:
- `wiki/concepts/harness-engineering.md` — discipline overview, the 4-pillar model (vibes/specs/skills/agents from Red Hat post)
- `wiki/concepts/prompt-compression.md` — LLMLingua-2 + our Pareto loop comparison
- `wiki/sources/anthropic-harness-design.md` — distilled from #5
- `wiki/sources/openai-harness-engineering.md` — distilled from #3
- `wiki/sources/inspect-ai-evals.md` — once #12 returns

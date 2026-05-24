# Omni Analytics — Agentic Harness Research Findings

**Source video (no transcript available):** [Building the best agentic analytics harness: Powered by Claude, built with Claude Code](https://www.youtube.com/watch?v=K4-flzsPraE) — Chris Merrick (Cofounder & CTO, Omni)

**Research date:** 2026-05-24
**Researcher:** sub-agent dispatched from `eval_layer` v0.3 prep
**Goal:** Recover the harness-engineering content of the captioned-less talk by mining Omni's blog + docs + ecosystem write-ups.

---

## 1. Sources found

| # | URL | Type | Date | Relevance (≤2 sentences) |
|---|---|---|---|---|
| S1 | https://omni.co/blog/building-omnis-architecture-for-agentic-analytics | Omni eng blog (Chris Merrick / Omni team) | 2026 | Primary written counterpart to the talk. Describes the coordinator pattern, the 3-tool toolbox, the summarization sub-agent, and conversation-memory reconstruction. |
| S2 | https://omni.co/blog/moving-beyond-simple-questions-with-agentic-ai | Omni product blog | 2026 | Describes the coordinator's 5-phase loop (plan → select → execute → validate → synthesize) and the role of the semantic layer as a guard. |
| S3 | https://omni.co/blog/announcing-claude-connector-and-claude-skills | Omni product blog | 2026-03-17 | Names the 8 open-source skills Omni ships, distinguishes connector (MCP) from skills (instruction packs), and shows the Claude-specific surface. |
| S4 | https://docs.omni.co/ai/mcp | Omni docs | live | Verbatim tool descriptions for `pickModel`, `pickTopic`, `getData`, `searchOmniDocs` — i.e. the MCP-server tool sizing. |
| S5 | https://docs.omni.co/developers/agent-skills | Omni docs | live | Inventory of 9 skills + 3 agents loaded in Claude Code; cross-platform loading matrix; agent-routing examples. |
| S6 | https://omni.co/blog/introducing-omnis-mcp-server | Omni product blog | 2026 | Rationale for the semantic-layer-bound MCP server; explicit anti-hallucination stance vs raw text-to-SQL. |
| S7 | https://omni.co/blog/modeling-google-analytics-data-with-openai-codex-and-four-mcp-servers | Omni eng blog | 2026 | Concrete pattern: 3-layer agent team (Reference / Development / Verification) with an AGENTS.md operating contract and parity-based acceptance test. |
| S8 | https://omni.co/ai | Omni product page | live | Confirms model routing: AWS Bedrock-hosted Claude for most tasks, OpenAI only for advanced visualizations. |
| S9 | https://omni.co/blog/announcing-omnis-modeling-agent | Omni product blog | 2026-04-09 | Names 3 execution modes for the modeling agent: Sandbox / Review / Auto. |
| S10 | https://github.com/exploreomni/omni-agent-skills | GitHub (Omni) | live | Canonical source of the open-sourced skill folders (referenced; not fetched). Useful if we want to inspect actual SKILL.md sizing. |
| S11 | https://www.businesswire.com/news/home/20260423569749/en/Omni-Raises-Series-C-at-$1.5B-Valuation-Building-the-AI-Analytics-Platform-for-the-Enterprise | Press release | 2026-04-23 | Confirms scale: Series C at $1.5B, "best agentic harness for analytics, powered by Claude." Context only. |

**Sources that turned up empty / off-target (documented so we don't re-search):**
- No Anthropic case study page on Omni was found.
- No third-party recap/notes of the K4-flzsPraE talk on AI Engineer / Code with Claude / Latent Space / DataEngineeringPodcast (Merrick's earlier DEP appearance is pre-agentic and not relevant).
- No Chris Merrick X/Twitter thread expanding on the talk.
- No Anthropic-side blog post on Omni's harness.

---

## 2. Extracted harness-design choices

### 2.1 Coordinator + sub-agent topology (S1, S2)

- A **single coordinator agent** "plans actions, selects tools, executes queries, evaluates results, and decides what to do next." It is the only entity that decides next-action.
- The coordinator runs a **5-phase explicit loop per turn**:
  1. Reason through an analysis plan
  2. Decide actions per step
  3. Execute against the semantic model
  4. Inspect results; retry if wrong
  5. Synthesize an actionable summary
- **One sub-agent** (summarization) — operates with its **own context window** so big query results don't congest the coordinator's context.
- Mid-flight adaptation: "lets the AI adapt mid-flight, retry when things break, or stop when it has something useful to show."

### 2.2 Tool sizing — small, focused toolbox (S1, S4)

Three (sometimes four) tools on the MCP surface. **Verbatim descriptions** from S4:
- `pickModel`: "returns a list of available models and their IDs. The MCP client uses this to select which model to query."
- `pickTopic`: "Once a model is selected, this tool returns the available topics within that model. The MCP client selects the most relevant topic for your query."
- `getData`: "executes the query against the selected model and topic (or view, if the AI can query outside of topics), returning the results."
- `searchOmniDocs`: AI-powered docs search with citations.

Tools are **explicitly sequential / hierarchical** (pickModel → pickTopic → getData). Steps can be **bypassed by configuration** (e.g. providing a model ID up front, or `X-MCP-Query-All-Views` header) — the harness optimizes for fewer tool calls when context allows.

Internal (in-product) toolset is similarly small: Topic Picker + Query, Field Values, Summarization. **No mention of dozens of tools** — they aggressively keep the surface area tiny.

### 2.3 Skills layer (instruction packs) (S3, S5)

Skills are **folders of instructions** ("teaches Claude exactly how to handle specific Omni tasks"), loaded conditionally. 8–9 public skills + 3 agents, e.g. `omni-model-explorer`, `omni-model-builder`, `omni-query`, `omni-ai-optimizer`, `omni-admin`, `omni-embed`, `omni-content-explorer`, `omni-content-builder`. Skills are **versioned, open-sourced, reusable** — explicitly designed to amortize prompt engineering across sessions and customers.

Loading is platform-aware: Claude Code gets full plugin (9 skills, 3 agents), other harnesses get reduced shapes (e.g. Cursor + 3 `.mdc` rules).

### 2.4 Context / memory engineering (S1)

- **No hidden state assumed**: "every request starts as a blank slate ... if you want a model to 'remember' what's already happened in a conversation, you have to rebuild that memory yourself ... every. single. time."
- They explicitly serialize result sets **Arrow → CSV** for context insertion.
- **Prompt caching** is a first-class requirement of the memory layer.
- Sub-agent context isolation (see 2.1) is the main lever against context bloat.

### 2.5 Validation / guardrails (S1, S7)

- "Strict validation around tool inputs and outputs, detectors for malformed state, and integration tests."
- **Semantic layer as the hard guard**: agent never produces raw SQL; it produces *semantic queries* that the layer translates. Permissions are enforced **at query execution**, not at prompt time ("queries execute with that user's permissions, period").
- The Codex+4-MCP-servers piece (S7) introduces an explicit **3-layer agent team** with an AGENTS.md operating contract:
  - Reference layer (Context7 docs MCP)
  - Development layer (BigQuery MCP)
  - Verification layer (Omni MCP + GA4 MCP for parity)
- **Acceptance test = parity with source-system canonical reporting API**. "A model is only 'complete' when Omni's outputs match the source system's canonical reporting API." → this is their **golden-mode equivalent** for modeling work.

### 2.6 Execution modes — graded autonomy (S9)

The Modeling Agent ships with 3 execution modes:
- **Sandbox** — propose bundled changes for review
- **Review** — inline changes with approval gates
- **Auto** — immediate application

This is the operator-control dimension that the talk almost certainly elaborates on.

### 2.7 Model routing (S8)

"Currently uses AWS Bedrock-hosted Claude models for most tasks and OpenAI models only for advanced AI visualizations." → mixed-provider routing, Claude is the default workhorse, OpenAI is a niche tool. No mention of model-per-step routing within the coordinator.

### 2.8 Eval methodology — what we *did* and *did not* find

**Did find:**
- Parity-against-canonical-API as the modeling acceptance test (S7).
- Internal adoption + customer feedback loops as iteration signal (S6).
- Integration tests + detectors as the engineering guard (S1).

**Did NOT find (gaps):**
- No public numbers on accuracy / regression coverage.
- No public golden-dataset description (analogous to our `golden_datasets` table).
- No token-budget or CB-equivalent cost numbers.
- No description of a Pareto-style optimization loop. (Their leverage point is the semantic layer, not prompt shrinkage.)

---

## 3. Mapping to `tasks/v0.3-prompt-tool-optimizer-design.md`

| # | Omni choice | Our spec touchpoint | Category | Note |
|---|---|---|---|---|
| F1 | Single coordinator + 1 isolated summarization sub-agent (S1) | §4.1 architecture; §12 Phase-2 autonomous optimizer | **VALIDATION** | Confirms the design intuition behind our Phase-2 Approach C: a single planner with isolated sub-agents for heavy outputs is a battle-tested pattern. Suggests we keep our Phase-2 optimizer-agent context separate from the eval harness. |
| F2 | Tiny tool surface, 3–4 tools, sequential pick → pick → execute (S1, S4) | §5.2 ShrinkStrategy roster (currently 5) | **VALIDATION + soft ADDITION** | Reinforces that 5 strategies is the right order of magnitude. **Addition**: their tools are *steps in a pipeline*, not parallel alternatives — we might add a "PipelineStrategy" composite for Phase-2 (e.g. shrink-then-canonicalize) rather than only parallel sampling. |
| F3 | Verbatim tool descriptions are minimal (1 sentence each, S4) | §5.7 Tool-Audit page (7_Tool_Audit.py); §5.3 ToolAuditHarness fidelity scoring | **VALIDATION** | Omni's own tool descriptions are already minimal (~1 sentence). Real-world targets for our Tool-Audit shrink strategies likely sit at the verbose end — the audit feature is well-placed. Anchor: if Omni's shipping tools look like S4's one-liners, our fidelity-judge threshold should be calibrated so it doesn't shrink past that floor. |
| F4 | Conversation memory must be *reconstructed every request* + prompt-cache aware (S1) | §5.3 `PromptEvalHarness` scratch-agent-task pattern (DEC-9) | **VALIDATION** | Confirms our DEC-9 instinct: per-variant eval must rebuild context honestly. Their "rebuild memory every. single. time." is the same posture as our `create_agent_task → run → delete_agent_task` cycle. |
| F5 | Result serialization Arrow → CSV before injection (S1) | Not currently in spec | **ADDITION (Phase 2)** | If we ever evaluate AUTs that return tabular results (analytics bots), we should add a normalization step before judge call. Note for Phase-2 backlog: a `ResultNormalizer` plug-point in `PromptEvalHarness`. |
| F6 | "Strict validation around tool inputs and outputs, detectors for malformed state, integration tests" (S1) | §8 testing strategy | **VALIDATION** | Our integration test plan (`test_optimizer_end_to_end.py`) + Pareto front filter that drops failed variants implements the same shape. No change. |
| F7 | Semantic layer as hard guard; agent emits semantic queries, layer enforces permissions (S1, S2, S6) | Not applicable to optimizer; relevant for Blockbrain harness analogy | **N/A (out of scope for v0.3)** | Omni's leverage point is the semantic layer; we don't have an equivalent for Blockbrain. Note for future product positioning: our Tool-Audit is the closest analogue (a "system-prompt budget" guard). |
| F8 | 3-layer agent team (Reference / Development / Verification) with AGENTS.md operating contract (S7) | §12 Phase-2 sketch | **ADDITION** | A genuinely new pattern worth lifting: define the optimizer agent's contract in a checked-in `OPTIMIZER_AGENT.md` (or similar) listing rules like "never accept a variant below baseline length without fidelity check". Cheap to add; raises auditability. |
| F9 | Parity-against-canonical-API as acceptance test (S7) | §3.2 Golden-mode (already in v0.2); §5.3 fidelity scoring | **VALIDATION** | Their "parity = acceptance" is exactly our golden-mode philosophy. Confirms that for tool-description optimization, a parity-style check (does the candidate still describe the same tool unambiguously?) is the right signal — and supports our DEC-4. |
| F10 | Graded autonomy: Sandbox / Review / Auto execution modes (S9) | Not in spec; relevant for Phase-2 autonomous optimizer | **ADDITION** | Recommend mirroring this trichotomy in the Phase-2 autonomous optimizer agent UI: a single dial for how much human approval each accepted variant requires before being saved/applied. Concrete UI improvement on top of §12. |
| F11 | Mixed-provider routing (Claude for default, OpenAI for niche) (S8) | DEC-1 (Haiku 4.5 via Blockbrain) | **VALIDATION** | Reinforces our DEC-1 logic: pick the cheapest viable model for the workhorse role, reserve premium models for specialized sub-tasks. No change. |
| F12 | Skills as **versioned instruction packs**, reusable across sessions (S3, S5) | Out of scope for v0.3 | **ADDITION (Phase 3)** | Long-term: customer-facing "shrink-strategy packs" that bundle a strategy + its fidelity prompt + recommended thresholds. Useful for cross-tenant reports. Add to §12 Phase-3 line item. |
| F13 | **Absent**: no public eval numbers, no golden-dataset description, no token-budget numbers | Our §5.5 schema v4, §9 cost guardrails | **CONTRADICTION (soft)** | Omni publicly underspecifies their eval rigor — likely because they treat it as proprietary. Our v0.3 *exposes* eval traces and CB numbers in the UI. This is a competitive differentiator worth calling out in the pitch deck: "we show our work." |
| F14 | **Absent**: no mention of a cost-optimization / Pareto loop on prompts or tool descriptions | Entire §5 of our spec | **CONTRADICTION (true)** | Omni's harness is optimized for *quality and governance*, not *cost*. They do not appear to run a cost-minimization loop. Our v0.3 occupies a different niche — cost-aware optimization is the gap we fill. Reinforces the pitch framing: "It's not Quality, it's Cost." |

---

## 4. Risks of relying on these findings

- **Selection bias**: Omni's blog is product marketing. Engineering reality is likely messier than the 5-phase coordinator suggests. Treat the verbatim quotes (S1, S4) as the ground truth; treat S2/S6 framings as aspirational.
- **No transcript = no quotes from Merrick himself**: the talk likely contains numbers (accuracy, latency, tool-call counts) that the blog omits. We could not recover them.
- **2026-recency**: most posts cited are 2026; the Modeling Agent is 2026-04-09 — newer than the K4 video may be. The talk content may already be evolving past what S1 describes.

---

## 5. ≤200-word summary

The search was **successful for harness-design recovery, partial for eval-rigor recovery**. The K4 video has no captions, but Omni's own engineering blog (S1 — "Building Omni's architecture for agentic analytics") is clearly the written counterpart and supplies the talk's core skeleton: a single coordinator running a 5-phase loop, **3 primary tools** (Topic-Picker+Query, Field-Values, Summarization), **one isolated summarization sub-agent**, conversation memory rebuilt every request, and the semantic layer as the non-negotiable guard. The MCP docs (S4) gave verbatim tool descriptions confirming Omni keeps their tool surface tiny and pipeline-shaped. S7 added a concrete multi-agent contract pattern (AGENTS.md + parity-as-acceptance-test) worth lifting for our Phase-2 sketch.

For our v0.3 spec: **most findings are validations** of design choices we already made (scratch-agent-task per variant, small strategy roster, fidelity-judge for tool descriptions, mixed-provider routing). The most useful additions are F8 (operating-contract markdown), F10 (Sandbox/Review/Auto autonomy dial), and F14 — Omni notably does **not** run a cost-optimization loop, which is exactly the gap our optimizer fills. No Anthropic case study or Merrick X-thread was found.

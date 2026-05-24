# Inspect AI Conventions — Interop Research

**Date:** 2026-05-24
**Author:** archivist (research subagent)
**Context:** `tasks/v0.3-prompt-tool-optimizer-design.md` §5.3 — should our `EvalHarness` Protocol mirror Inspect's `Task`/`Solver`/`Scorer`/`Dataset` conventions, or stay project-specific?
**Sources:**
- Official docs: https://inspect.aisi.org.uk/
- Repo: https://github.com/ukgovernmentbeis/inspect_ai
- Companion evals: https://github.com/ukgovernmentbeis/inspect_evals
- Context7 IDs: `/ukgovernmentbeis/inspect_ai`, `/websites/inspect_aisi_uk`

---

## 1. Inspect's core abstractions

### Task (the integration point)

```python
from inspect_ai import Task, task

@task
def my_eval():
    return Task(
        dataset=...,        # Dataset
        solver=[...],       # Solver | list[Solver] (chained)
        scorer=...,         # Scorer | list[Scorer]
        metrics=[...],      # optional aggregators
        time_limit=300,
        token_limit=50_000,
        fail_on_error=0.1,
        retry_on_error=2,
        sandbox="docker",
        tags=[...],
        metadata={...},
    )
```

The `@task` decorator registers the function so the `inspect eval` CLI and `eval()` API can discover it.

### Solver (the pipeline transformer)

```python
from inspect_ai.solver import Solver, TaskState, Generate, solver

# Protocol-shaped:
async def solve(state: TaskState, generate: Generate) -> TaskState: ...

@solver
def my_solver(opt: str = "default") -> Solver:
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        # mutate state.messages, call await generate(state)
        return await generate(state)
    return solve
```

Built-ins: `generate()`, `system_message()`, `chain_of_thought()`, `self_critique()`, `multiple_choice()`, `use_tools()`, `chain(...)`.

`TaskState` carries: `messages: list[ChatMessage]`, `output: ModelOutput`, `metadata: dict`, `target: Target`, plus mutation-friendly accessors (`metadata_as(PydanticModel)`).

### Scorer (the evaluator)

```python
from inspect_ai.scorer import scorer, Score, Target, accuracy, stderr

@scorer(metrics=[accuracy(), stderr()])
def my_scorer():
    async def score(state: TaskState, target: Target) -> Score:
        return Score(
            value="C" if ok else "I",     # Value: scalar OR Sequence OR Mapping[str, scalar]
            answer="extracted answer",
            explanation="why",
            metadata={...},
        )
    return score
```

`Score.value` type union: `str | int | float | bool | Sequence[...] | Mapping[str, ...]`. Built-ins: `includes`, `match`, `exact`, `pattern`, `f1`, `model_graded_qa`, `model_graded_fact`, `choice`, `math`. `multi_scorer([...])` composes scorers.

### Dataset

```python
from inspect_ai.dataset import Sample, MemoryDataset, csv_dataset, json_dataset, hf_dataset, FieldSpec

Sample(
    input="...",                  # str | list[ChatMessage]
    target="...",                 # str | list[str]
    id="...",
    metadata={...},
)
```

Loaders: in-memory, CSV, JSON/JSONL, Hugging Face. `FieldSpec` maps custom column names.

## 2. How scoring works

- **Per-sample:** scorer returns a `Score` with `value` that is **scalar OR structured**. Dictionary values (e.g. `{"a_count": 5, "e_count": 3}`) are supported and each key is independently aggregated.
- **Aggregation:** metrics on the `@scorer` decorator (`accuracy()`, `stderr()`, `mean()`). For dict-valued scores, metrics are spec'd per-key or via glob: `metrics={"*": [mean(), stderr()]}`.
- **Multi-scorer:** `multi_scorer([s1, s2])` runs several scorers and combines results into one `Score`.
- **Side fields:** `Score.answer` (extracted text), `Score.explanation` (judge reasoning), `Score.metadata` (free dict).

This is **richer** than our current `tuple[float, int]`.

## 3. Cost tracking

Cost/tokens are first-class:

- **`ModelUsage`** (per-model): `input_tokens`, `output_tokens`, `total_tokens`, plus cache/reasoning subtotals.
- **`EvalSample.model_usage: dict[str, ModelUsage]`** — per-sample, per-model.
- **`EvalStats.model_usage: dict[str, ModelUsage]`** — eval-level rollup.
- **Cost is derived** from token usage × built-in model price tables. Cost limits (`cost_limit=USD`) and budget triggers (`CostInterval`, `BudgetPercent`) are available at task/sample level.
- Custom CB cost (ours) would map cleanly into `metadata` on `ModelUsage` or as a custom metric.

Inspect tracks USD; we track Blockbrain Compute Blocks. Same shape, different unit.

## 4. Persistence

`.eval` file = ZIP archive (v0.3.46+; `.json` also supported). Structure:

```
_journal/start.json               # EvalSpec + EvalPlan
_journal/summaries_N.json         # incremental flushes
samples/sample_<id>_<epoch>.json  # full EvalSample per row
summaries.json                    # final summaries
reductions.json                   # score reductions across epochs
header.json                       # final EvalLog (status, results, stats)
```

`EvalLog` (Pydantic): `version`, `status` ("started" | "success" | "error"), `eval` (EvalSpec), `plan`, `results` (EvalResults: scores, sample counts), `stats` (EvalStats: timing + ModelUsage), `samples`, `error`, `tags`, `metadata`, `log_updates`.

`EvalSample` fields: `id`, `epoch`, `input`, `output`, `target`, `messages`, `events`, `scores: dict[str, Score]`, `model_usage`, `role_usage`, `metadata`.

APIs: `read_eval_log`, `write_eval_log`, `edit_eval_log` (with `TagsEdit` / `MetadataEdit` + `ProvenanceData`). Includes deduplication + zstd compression (10:1 ratios on typical benchmarks).

## 5. Adoption signals

- **UK AISI** — used for "nearly all" of their automated frontier-model evals (Hamel Husain, 2024-25; AISI blog).
- **Anthropic, Google DeepMind, Grok/xAI** — adopted as primary eval framework; AISI has formal access agreements with Anthropic, OpenAI, Google DeepMind, Meta for pre-deployment runs (Air Street Press, May 2026).
- **CAISI partnership** — DeepMind, Microsoft, xAI signed agreements covering Inspect-driven evaluations (Jan 2026).
- **Inspect Evals repo** — 100+ community benchmarks (coding, cyber, agentic, reasoning, multi-modal). Maintained by AISI + Arcadia Impact + Vector Institute.
- **License:** MIT, local-only (no cloud/paid tier).
- **Positioning:** model-capability/safety evals. **Application-level eval** (RAG, prompt-template tuning) is dominated by DeepEval / Braintrust / Confident AI — closer to what `eval_layer` targets.

Verdict: Inspect is **de facto standard for frontier-model safety evals**, not for "did my customer-support bot get cheaper". It's adjacent to our use case, not central.

## 6. Compatibility cost for `PromptEvalHarness`

| Path | Effort | Dep footprint | Breaking changes |
|---|---|---|---|
| **Full adoption** (replace Protocol with Inspect Task/Solver/Scorer; route AUT through Inspect's Model registry) | **L (3–5 d)** | `inspect-ai` + `pydantic` heavy tree; async runtime mandatory | Major: harness becomes async; UI thread model changes; persistence shifts to `.eval` files OR dual-write; ParetoOptimizer wraps a Task |
| **Partial alignment** (keep our Protocol but mirror **names** + return shape — `Score`-like dataclass instead of tuple; field names match `value`/`metadata`/`answer`; persistence column names map to `EvalSample` fields) | **S (½–1 d)** | None added | Minor: change return type of `EvalHarness.evaluate` to a small dataclass; update 2 harness impls + tests; one extra optimizer line that reads `.value` and `.metadata["cb_cost"]` |
| **Project-local (status quo)** | XS | None | None |

Blockers for full adoption on Mo/Di:
- Our Blockbrain bot does not fit Inspect's `Model` provider abstraction (scratch-agent-task pattern, DEC-9) — would need a custom provider.
- Inspect is async-first; our `ParetoOptimizer` uses `ThreadPoolExecutor` (DEC-6) because `BlockbrainClient` is sync `requests`.
- Inspect's persistence is `.eval` files, we ship SQLite schema v4 (DEC-5). Dual-write doubles testing surface.

## 7. Recommendation

**Partial alignment (S, ½–1 day).** Do NOT take the `inspect-ai` dependency for Mo/Di. DO rename our Protocol's return shape to mirror Inspect's `Score` so future interop is a 50-line adapter, not a rewrite.

### Concrete API sketch

```python
# llm_eval/optimizer/harness.py

from dataclasses import dataclass, field
from typing import Protocol, Any

@dataclass(frozen=True)
class EvalScore:
    """Inspect-aligned per-evaluation result. Compatible with inspect_ai.scorer.Score."""
    value: float                              # quality in [0, 1] (Inspect's Score.value)
    cb_cost: int                              # our domain metric (CB)
    answer: str | None = None                 # mirror Inspect
    explanation: str | None = None            # mirror Inspect
    metadata: dict[str, Any] = field(default_factory=dict)
    # convention: token breakdowns live under metadata["model_usage"] = {"input_tokens": ..., "output_tokens": ...}

class EvalHarness(Protocol):
    def evaluate(self, candidate: str) -> EvalScore: ...
```

Migration impact:
- `ParetoOptimizer` reads `score.value`, `score.cb_cost` instead of tuple unpack — 2 lines.
- `PromptEvalHarness` / `ToolAuditHarness` return `EvalScore(value=..., cb_cost=..., metadata={"per_query_scores": [...], "model_usage": {...}})`.
- Pareto-front comparator key unchanged: `(score.value, -score.cb_cost)`.
- Persistence schema v4 gains `metadata_json TEXT` column — already implied by `history_json`.

When (if) we want Inspect compat in Phase-2/3:
- Write a thin `InspectHarnessAdapter` that wraps a `Task` into our `EvalHarness`. Maps `EvalSample.scores["main"].value` → `EvalScore.value`, `EvalSample.model_usage.total_tokens` × CB rate → `EvalScore.cb_cost`. Estimate: ~100 LOC + tests.
- Optionally emit `.eval`-format dump alongside SQLite via a `to_eval_log()` exporter on `OptimizationRun`.

### Why not full adoption now

1. We ship in **2–3 days**. Adding `inspect-ai` triggers async refactor across optimizer + UI + Blockbrain client. That's the wrong fight before the FDE pitch.
2. Inspect's sweet spot (frontier-model capability/safety) is adjacent, not aligned, to our domain (per-bot prompt/tool cost optimization). Our value prop is CB cost reduction on real Blockbrain bots — not a benchmark suite.
3. Partial alignment costs us nothing today and buys a clean upgrade path. Naming mirrors `value` / `metadata` / `answer` / `explanation` — the four fields a future adapter needs. The hard parts (provider integration, persistence) are deferrable.

### Decision flag

This recommendation should be recorded as **DEC-10** in `tasks/v0.3-prompt-tool-optimizer-design.md` §11, and a follow-up entry added to `tasks/notes.md` for the Phase-2 adapter scope.

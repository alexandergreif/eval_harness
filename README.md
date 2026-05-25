# llm_eval — LLM Evaluation Pipeline

An LLM-as-Judge evaluation library for Blockbrain Cortex workflows. Automatically assess LLM outputs for quality, consistency, and business value using a dedicated Judge-Bot that runs on the Blockbrain API. Results are persisted to local SQLite for audit trails and pass-rate tracking.

**V0.2:** Adds Golden dataset evaluation mode (layered strategy: exact match → cosine similarity → LLM-judge fallback) plus a local Streamlit "Eval Workbench" UI with configuration, evaluation, dataset management, history, and analytics dashboards.

## Requirements

- Python 3.11 or higher
- Network access to Blockbrain Cortex API (https://blocky.theblockbrain.ai)
- Valid Blockbrain API key
- Blockbrain Judge-Bot and Judge-Agent configured in your Blockbrain workspace

### Dependencies (V0.2)

| Dependency | Size | Notes |
|------------|------|-------|
| `sentence-transformers` | ~85MB (model) | Required for Golden mode. Downloaded from huggingface.co on first use. |
| `PyTorch` (transitive) | ~500MB | Transitive dependency of sentence-transformers. |
| `streamlit` | ~50MB | Optional UI extra only. |
| `tomli-w` | <1MB | Optional UI extra for writing TOML settings. |

**Total footprint for Golden mode:** ~600MB (PyTorch + sentence-transformers + model).
The model is cached in `~/.cache/torch/sentence_transformers/` after first download.

## Installation

Clone the repository and install in development mode:

```bash
git clone <repo_url>
cd eval_layer
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e .
```

To install the Streamlit UI extras:

```bash
pip install -e '.[ui]'
```

To run tests during development:

```bash
pip install -e ".[dev]"
pytest llm_eval/tests/
```

## Eval Workbench UI

Launch the local Streamlit dashboard:

```bash
streamlit run llm_eval_ui/app.py --server.address localhost --server.port 8501
```

**Security note (V0.2-SEC-9):** The Eval Workbench is designed for single-user localhost
use only. It has no authentication, no CSRF protection, and no session isolation. Do not
expose it on a network interface. On shared machines, any user can access the UI at
localhost:8501 and any local user with the same UID can read the API key from
`~/.config/llm_eval/ui_settings.toml` (chmod 0o600 is applied but only guards against
other UIDs).

Settings are persisted to `$XDG_CONFIG_HOME/llm_eval/ui_settings.toml` (or
`~/.config/llm_eval/ui_settings.toml`). The API key is stored in **plaintext**. For
production use, set `BLOCKBRAIN_API_KEY` as an environment variable instead.

## Configuration

Set the following environment variables in a `.env` file (see `.env.example`):

| Variable | Required | Description |
|----------|----------|-------------|
| `BLOCKBRAIN_API_KEY` | Yes | Your Blockbrain API authentication token |
| `JUDGE_BOT_ID` | Yes | ID of the Judge-Bot created in Blockbrain UI |
| `JUDGE_AGENT_TASK_ID` | Yes | Task ID of the Judge-Agent (the evaluation prompt) |
| `BLOCKBRAIN_BASE_URL` | No | Blockbrain API base URL (default: https://blocky.theblockbrain.ai). Must use HTTPS. |

Load configuration from environment variables:

```python
from llm_eval import EvalConfig

config = EvalConfig.from_env()
```

Or pass explicitly:

```python
from llm_eval import EvalConfig

config = EvalConfig(
    blockbrain_api_key="sk-...",
    judge_bot_id="bot-123",
    judge_agent_task_id="task-456",
)
```

Missing or invalid configuration raises `ConfigurationError`.

## Blockbrain Setup

To use this library, you must first configure a Judge-Bot and Judge-Agent in Blockbrain:

### 1. Create a Judge-Bot

In Blockbrain UI:
1. Go to **Bots** and create a new bot (name: "Judge-Bot" or similar)
2. Note the **Bot ID** — you will need this as `JUDGE_BOT_ID`

### 2. Create a Judge-Agent

1. In the Judge-Bot, create a new Agent (name: "Judge-Agent")
2. Set the **System Prompt** to the evaluation criteria. You can copy the prompt template from `llm_eval/judge.py`:

```python
from llm_eval.judge import JUDGE_SYSTEM_PROMPT
print(JUDGE_SYSTEM_PROMPT)
```

The template includes:
- Security warnings about untrusted input (prompt injection mitigation)
- Evaluation criteria (accuracy, consistency, task_success, hallucination_risk)
- Instructions to return a JSON response with scores 0.0-1.0

3. Verify the Agent is set to **non-streaming** mode (enableStreaming=false)
4. Note the **Agent Task ID** — you will need this as `JUDGE_AGENT_TASK_ID`

## Quick Start

Evaluate a single LLM output:

```python
from llm_eval import run_eval, EvalInput, EvalConfig, EvalMode

config = EvalConfig.from_env()

eval_input = EvalInput(
    prompt="What is the capital of France?",
    output="The capital of France is Paris.",
    model="gpt-4o",
    mode=EvalMode.JUDGE,
)

result = run_eval(eval_input, config)

print(f"Score: {result.score}")
print(f"Passed: {result.passed}")
print(f"Reasoning: {result.reasoning}")
```

Evaluate all messages in an existing Cortex conversation:

```python
from llm_eval import run_eval_for_conversation, EvalConfig

config = EvalConfig.from_env()
convo_id = "cortex-convo-123"

results = run_eval_for_conversation(convo_id, config=config)

for result in results:
    print(f"Convo {result.convo_id}: {result.score:.2f} — {result.passed}")
```

Batch-evaluate multiple conversations (for cron-driven daily runs):

```python
from llm_eval import run_batch_eval, EvalConfig
from datetime import datetime, timedelta

config = EvalConfig.from_env()

# Evaluate conversations added in the last 24 hours
yesterday = (datetime.utcnow() - timedelta(days=1)).isoformat()
convo_ids = ["cortex-convo-1", "cortex-convo-2", "cortex-convo-3"]

batch_result = run_batch_eval(
    since=yesterday,
    convo_ids=convo_ids,
    config=config,
)

print(f"Evaluated: {len(batch_result.results)} conversations")
print(f"Failures: {len(batch_result.failures)}")
for convo_id, error_msg in batch_result.failures:
    print(f"  {convo_id}: {error_msg}")
```

## Golden Mode (V0.2)

Golden Mode evaluates LLM outputs against a reference dataset using a layered strategy. No Judge-Bot is required.

**Layered Strategy:**
1. **Exact Match (fastest):** Outputs matching expected output exactly (after whitespace strip) score 1.0
2. **Cosine Similarity (local inference):** Using `sentence-transformers/all-MiniLM-L6-v2`, compute cosine similarity between output and expected output. Scores >= 0.6 are accepted; lower scores fall through.
3. **LLM-Judge Fallback (network call):** If cosine similarity < 0.6, delegate to the Judge-Bot for qualitative evaluation

**Usage:**

```python
from llm_eval import run_eval, EvalInput, EvalConfig, EvalMode, GoldenCase

config = EvalConfig.from_env()

# Define golden cases inline
golden_cases = [
    GoldenCase(input="What is 2+2?", expected_output="4"),
    GoldenCase(input="Capital of France?", expected_output="Paris"),
]

eval_input = EvalInput(
    mode=EvalMode.GOLDEN,
    prompt="Answer the question",
    output="The answer is 4",
    model="gpt-4o",
    golden_dataset=golden_cases,  # Pass cases inline
)

result = run_eval(eval_input, config)
print(f"Score: {result.score}, Passed: {result.passed}")
```

**Golden Dataset Persistence (UI only):**
The Streamlit UI allows you to upload golden datasets as JSON or CSV files, save them to the local database, and reuse them across multiple evaluations. Persisted datasets have a UUID and name. When you select a saved dataset in the UI, the `golden_dataset_id` field is populated and linked via a foreign key to the evaluation result for audit trails.

**Golden Dataset File Formats:**

**JSON format** (array of objects):
```json
[
  {"input": "What is 2+2?", "expected_output": "4"},
  {"input": "Capital of France?", "expected_output": "Paris"}
]
```

**CSV format** (with headers):
```
input,expected_output
What is 2+2?,4
Capital of France?,Paris
```

**Constraints:**
- Maximum file size: 1 MB
- Maximum cases per file: 10,000
- Maximum characters per field: 50,000

## Public API

### `run_eval(eval_input, config=None) -> EvalResult`

Evaluate a single LLM output using either Judge-Bot mode or Golden mode.

**Judge Mode Steps (mode=EvalMode.JUDGE):**
1. Validates the input
2. Builds the judge prompt from the output and criteria
3. Creates an ephemeral conversation on Blockbrain
4. Sends the prompt to the Judge-Agent and waits for a response
5. Parses the JSON response into scores and reasoning
6. Calculates token-based cost
7. Persists the result to SQLite
8. Cleans up the ephemeral conversation
9. Returns an `EvalResult`

**Golden Mode Steps (mode=EvalMode.GOLDEN):**
1. Validates the input (requires golden_dataset or golden_dataset_id)
2. Applies layered strategy: exact match → cosine similarity → LLM-judge fallback
3. Persists the result to SQLite
4. Returns an `EvalResult`

**Example (Judge Mode):**

```python
from llm_eval import run_eval, EvalInput, EvalConfig, EvalMode

config = EvalConfig.from_env()
eval_input = EvalInput(
    prompt="Explain quantum entanglement",
    output="Quantum entanglement is a phenomenon...",
    model="gpt-4o",
    threshold=0.75,  # Override default 0.7
    mode=EvalMode.JUDGE,
)

result = run_eval(eval_input, config)
assert result.passed  # True if score >= threshold
```

**Arguments:**
- `eval_input` (EvalInput): Input to evaluate (specify mode=EvalMode.JUDGE or mode=EvalMode.GOLDEN)
- `config` (EvalConfig, optional): Runtime config. If None, raises ConfigurationError.

**Returns:**
- `EvalResult` with score, pass/fail status, dimension scores, reasoning, cost, and timestamp.

**Raises:**
- `ConfigurationError`: If config is missing or required fields are empty
- `BlockbrainAPIError`: On Blockbrain HTTP failures (non-200, timeout, etc.)
- `JudgeParseError`: If judge response cannot be parsed as valid JSON

---

### `run_eval_for_conversation(convo_id, threshold=0.7, eval_criteria=None, config=None) -> list[EvalResult]`

Evaluate all assistant messages in an existing Cortex conversation.

**Steps:**
1. Fetches conversation messages from Blockbrain
2. Pairs user prompts with assistant responses
3. For each pair, calls `run_eval()` with mode="judge"
4. Returns list of all EvalResults

**Example:**

```python
from llm_eval import run_eval_for_conversation, EvalConfig

config = EvalConfig.from_env()
convo_id = "user-convo-abc123"

results = run_eval_for_conversation(
    convo_id,
    threshold=0.8,
    eval_criteria=["accuracy", "consistency"],
    config=config,
)

for result in results:
    print(f"Turn {result.id}: {result.score:.2f} — {'PASS' if result.passed else 'FAIL'}")
```

**Arguments:**
- `convo_id` (str): Cortex conversation ID to evaluate
- `threshold` (float): Score threshold for pass/fail (0.0-1.0, default 0.7)
- `eval_criteria` (list[str], optional): Evaluation criteria (default: accuracy, consistency, task_success, hallucination_risk)
- `config` (EvalConfig, optional): Runtime config

**Returns:**
- List of `EvalResult` objects (one per assistant turn in the conversation)

**Raises:**
- Same as `run_eval()`, plus `BlockbrainAPIError` for message-fetch failures

---

### `run_batch_eval(since, convo_ids=None, threshold=0.7, eval_criteria=None, config=None) -> BatchEvalResult`

Batch-evaluate multiple conversations. Designed for cron-driven daily runs.

**Steps:**
1. For each conversation ID, calls `run_eval_for_conversation()`
2. Aggregates all results and errors into a `BatchEvalResult`
3. Error isolation: if one conversation fails with `LLMEvalError`, that conversation is skipped and evaluation continues for the rest
4. Non-`LLMEvalError` exceptions (e.g., programming bugs) still propagate

**Example:**

```python
from llm_eval import run_batch_eval, EvalConfig
from datetime import datetime, timedelta

config = EvalConfig.from_env()

# Evaluate all conversations from the last 7 days
since = (datetime.utcnow() - timedelta(days=7)).isoformat()
convo_ids = ["convo-1", "convo-2", "convo-3", ...]

batch = run_batch_eval(
    since=since,
    convo_ids=convo_ids,
    threshold=0.75,
    config=config,
)

print(f"Passed: {sum(1 for r in batch.results if r.passed)}/{len(batch.results)}")
for convo_id, error in batch.failures:
    print(f"Failed {convo_id}: {error}")
```

**Arguments:**
- `since` (str): ISO-8601 UTC timestamp string. Used for post-processing filtering (not for discovering conversations; see Notes below).
- `convo_ids` (list[str], optional): Conversation IDs to evaluate. If provided, only these are evaluated.
- `threshold`, `eval_criteria`, `config`: Same as `run_eval_for_conversation()`

**Returns:**
- `BatchEvalResult` with:
  - `results`: list of all successfully evaluated `EvalResult` objects
  - `failures`: list of (convo_id, error_message) tuples

**Notes:**
- The `since` parameter is informational and used for filtering already-persisted results, NOT for discovering conversations from Blockbrain. There is no Blockbrain endpoint to list conversations by date in MVP. You must provide the conversation IDs explicitly.
- All writes are wrapped in a single SQLite transaction for atomicity and write performance.

---

## Prompt & Tool-Description Optimizer (V0.3)

The optimizer applies iterative prompt and tool-description shrinking using the Blockbrain Haiku service to reduce compute-block costs while maintaining quality. It uses a Pareto-front algorithm to balance cost and score, and provides structured failure tracking for debugging.

### Overview

**`ParetoOptimizer`** — Main entry point for cost reduction:

```python
from llm_eval import (
    ParetoOptimizer, PromptEvalHarness, ToolAuditHarness,
    default_strategies, CB_RATE_TABLE, count_tokens
)
from llm_eval import EvalConfig, BlockbrainClient

config = EvalConfig.from_env()
bb_client = BlockbrainClient(
    api_key=config.blockbrain_api_key,
    base_url=config.blockbrain_base_url,
)

# Create an eval harness for your app-under-test (AUT)
harness = PromptEvalHarness(
    aut_bot_id="your-bot-id",
    aut_model="gpt-4o",
    test_queries=["Query 1", "Query 2"],  # Representative test cases
    judge_config=config,
    eval_criteria=["accuracy", "consistency"],
    bb_client=bb_client,
    runs_per_query=3,  # Number of times each query is run (intra-query stability)
)

# Initialize the optimizer
optimizer = ParetoOptimizer(
    baseline_text="Your original prompt",
    harness=harness,
    strategies=default_strategies(),  # 5 built-in shrink strategies
    max_iterations=10,
    per_task_timeout=30.0,  # seconds per strategy attempt
    cost_threshold=0.8,  # Stop if quality drops below 80%
    cost_estimator=None,  # Uses tiktoken + Botticelli CB rate table
)

# Optional: register sweep_orphaned_scratch_tasks for crash recovery
optimizer.set_sweep_client(bb_client, "your-bot-id")

# Run the optimization loop
run = optimizer.optimize()

# Inspect results
for log in run.iteration_logs:
    print(f"Iteration {log.number}: {len(log.pareto)} variants on Pareto front")
    if log.best_variant:
        print(f"  Best: {log.best_variant.cost} CB @ {log.best_variant.score:.2f} score")

print(f"Final: {run.best_candidate.cost} CB (from {run.baseline_cost})")
```

**Key classes:**

| Class | Purpose |
|-------|---------|
| `ParetoOptimizer` | Iterative loop: sample variants, evaluate, filter Pareto front, stop on convergence or budget exhaustion |
| `PromptEvalHarness` | Evaluate a candidate prompt by: creating a scratch agent task, running test queries, judging outputs, deleting task (finally:) |
| `ToolAuditHarness` | Score tool descriptions on fidelity (0.0–1.0 via judge LLM) and measure CB token cost |
| `Variant` | One candidate prompt/description with (text, score, cost, strategy, iteration, variance) |
| `IterationLog` | Per-iteration record: Pareto front, best candidate, failures, stop reason |
| `OptimizationRun` | Complete optimization result: baseline, best candidate, all iteration logs, DB row ID |
| `EvalScore` | Score + metadata: value (float or None), cb_cost, cost_variance, answer, explanation, metadata dict |
| `FailureReason` | Enum classifying variant failure: TIMEOUT, NETWORK, JUDGE_UNKNOWN, EVAL_LIKELY_BROKEN |
| `StopReason` | Enum explaining why optimization stopped: CONVERGED, BUDGET_EXHAUSTED, QUALITY_THRESHOLD_UNREACHABLE, MAX_ITER, ABORTED, EVAL_LIKELY_BROKEN |

### Shrink Strategies

Five shrink strategies are included. Each variant is a (text, cost, score) triple. Strategies are applied in parallel via ThreadPoolExecutor.

1. **`CompressMarkup`** (Deterministic)
   - Removes markdown syntax, XML tags, verbose whitespace
   - No LLM call; safe to apply everywhere
   
2. **`RemoveExamples`** (LLM-driven via Haiku)
   - Identifies and removes example passages
   - Passes the modified text to Blockbrain Haiku with instruction: "Remove in-context examples but preserve the task definition"

3. **`DropPoliteness`** (LLM-driven)
   - Removes polite phrases ("please", "thank you", etc.)
   - Instruction: "Remove politeness markers while preserving intent"

4. **`UseShorthand`** (LLM-driven)
   - Replaces verbose phrases with shorter equivalents
   - Instruction: "Use shorter synonyms and abbreviations without losing meaning"

5. **`StripRationale`** (LLM-driven)
   - Removes explanation passages and justifications
   - Instruction: "Remove explanatory passages; keep only the task and constraints"

**Custom strategies:** Implement the `ShrinkStrategy` protocol (an `apply(candidate: str) -> str` method) and pass a list to `ParetoOptimizer`:

```python
from llm_eval import ShrinkStrategy

class MyStrategy(ShrinkStrategy):
    def apply(self, candidate: str) -> str:
        # Return modified version or raise TimeoutError / RuntimeError on failure
        return modified_text
```

### Compute-Block Cost Estimation

Costs are **estimates** based on token counts × Blockbrain's Botticelli compute-block rate table. Accuracy is ±10% vs real analytics.

**`CB_RATE_TABLE`** — Pre-computed rates (tokens per compute block) for 13 models:
- `gpt-4o`: 1000 tokens/block
- `gpt-4o-mini`: 4000 tokens/block
- `claude-3-5-sonnet`: 2000 tokens/block
- Plus 10 others (see `llm_eval.optimizer.cost_estimator.CB_RATE_TABLE`)

**`count_tokens(text, model)`** — Token count for a string:
- Uses `tiktoken.encoding_for_model("cl100k_base")` for known models (gpt-4o, gpt-4o-mini, etc.)
- Falls back to `len(text) / 4` for unknown models

**`estimate_cb_cost(model, prompt_tokens, completion_tokens)`** — Ceil-rounded compute-block cost:
```python
from llm_eval import estimate_cb_cost, count_tokens

prompt = "Explain quantum..."
completion = "Quantum entanglement is..."

p_tokens = count_tokens(prompt, "gpt-4o")
c_tokens = count_tokens(completion, "gpt-4o")
cost_cb = estimate_cb_cost(model="gpt-4o", prompt_tokens=p_tokens, completion_tokens=c_tokens)
print(f"{cost_cb} compute blocks")
```

**Metadata:** Each `EvalScore` includes `cb_cost` (total) and `cost_variance` (stdev across runs). Variance measures intra-query stability: how much does cost vary when the same query runs N times?

### Tool-Description Audit

**`ToolAuditHarness`** — Score each tool description on fidelity and measure token footprint:

```python
from llm_eval import ToolAuditHarness

audit = ToolAuditHarness(
    aut_bot_id="your-bot-id",
    aut_model="gpt-4o",
    tools=[
        {"name": "search", "description": "Search the web"},
        {"name": "calculator", "description": "Perform calculations"},
    ],
    judge_config=config,
    bb_client=bb_client,
)

scores = audit.evaluate(tools)  # List[EvalScore]
# Each EvalScore has fidelity (0.0–1.0) in value, CB cost in cb_cost
```

The harness routes each tool description through a fidelity judge ("Does this description accurately convey the tool's purpose?") and sums the token footprint cost.

### Persistence & History

Optimization runs are persisted to the same SQLite database (`evals.db`). Query runs via:

```python
from llm_eval.persistence import EvalDAO

dao = EvalDAO(db_path="/path/to/evals.db")

# List all optimization runs
runs = dao.list_optimization_runs(mode="prompt")  # or "tool_desc"

# Get a specific run
run = dao.get_optimization_run("run-uuid")

# EvalScore(value, cb_cost, cost_variance, answer, explanation, metadata)
for log in run.iteration_logs:
    for variant in log.pareto:
        print(f"Variant: {variant.cost} CB @ {variant.score:.2f} score")
```

---

## Data Types

All public data types are importable from `llm_eval`:

```python
from llm_eval import (
    EvalInput, EvalResult, EvalConfig,
    EvalMode, EvalDimensions, HallucinationRisk,
    GoldenCase, GoldenCaseResult, TokenUsage, BatchEvalResult,
)
```

See `llm_eval/types.py` for detailed field definitions. Key types:

| Type | Purpose |
|------|---------|
| `EvalInput` | Input to evaluation (prompt, output, model, mode, criteria, threshold, golden_dataset, golden_dataset_id) |
| `EvalResult` | Output of a single evaluation (score, pass/fail, dimensions, reasoning, cost, golden_dataset_id FK) |
| `EvalDimensions` | Per-dimension scores (accuracy, consistency, task_success, hallucination_risk) |
| `EvalConfig` | Runtime configuration (API key, bot/agent IDs, timeouts, db_path) |
| `BatchEvalResult` | Aggregate output of `run_batch_eval()` (results + failures) |
| `EvalMode` | Evaluation mode enum (JUDGE, GOLDEN) |
| `HallucinationRisk` | Enum (LOW, MEDIUM, HIGH) |
| `TokenUsage` | Token counts from judge LLM call |
| `GoldenCase` | Input/expected-output pair for golden dataset mode |
| `GoldenCaseResult` | Output of golden-mode case evaluation (input, expected_output, actual_output, strategy, score, reasoning) |

**V0.3 Optimizer Types:**

```python
from llm_eval import (
    EvalScore, Variant, IterationLog, OptimizationRun,
    FailureReason, StopReason,
)
```

| Type | Purpose |
|------|---------|
| `EvalScore` | Structured evaluation result: value (float or None), cb_cost (int), cost_variance (float), answer, explanation, metadata dict. Used by harnesses and returned by optimizer runs. |
| `Variant` | Single prompt/tool variant in optimization: text, score, cost, strategy name, iteration number, variance |
| `IterationLog` | Per-iteration snapshot: number, pareto-front variants, best candidate, failures, stop reason |
| `OptimizationRun` | Complete optimization result: baseline text/cost, best candidate, all iteration logs, stop reason, DB row ID |
| `FailureReason` | Enum: TIMEOUT (strategy hung >per_task_timeout), NETWORK (HTTP error), JUDGE_UNKNOWN (judge abstained, score=None), EVAL_LIKELY_BROKEN (baseline or all variants failed) |
| `StopReason` | Enum: CONVERGED (new_best.cost >= best.cost), BUDGET_EXHAUSTED (max strategies applied), QUALITY_THRESHOLD_UNREACHABLE (best.score < threshold), MAX_ITER (iterations exhausted), ABORTED (cancel_event set), EVAL_LIKELY_BROKEN |

## Error Handling

The library raises two main categories of errors:

1. **`LLMEvalError` subclasses** — Library configuration and evaluation errors:
   - `ConfigurationError`: Missing or invalid config (API key, bot ID, base URL scheme)
   - `BlockbrainAPIError`: Blockbrain API returned non-200 or malformed response
   - `JudgeParseError`: Judge response is not valid JSON or has out-of-range scores

2. **`requests.RequestException` subclasses** — Transport errors NOT wrapped by the library:
   - `requests.Timeout`: HTTP request timed out
   - `requests.ConnectionError`: Network error (DNS, connection refused, etc.)

**You must catch both categories** when calling the library. This distinction allows you to apply different retry strategies for application errors (config problems do not benefit from retry) versus transport errors (exponential backoff is appropriate):

```python
from llm_eval import run_eval, EvalInput, EvalConfig, LLMEvalError
import requests

config = EvalConfig.from_env()
eval_input = EvalInput(...)

try:
    result = run_eval(eval_input, config)
except LLMEvalError as e:
    # Configuration error, API error, parse error
    print(f"Evaluation error: {e}")
    # Configuration errors should not be retried; apply selective retry logic for BlockbrainAPIError
except requests.RequestException as e:
    # Transport error (timeout, connection error, etc.)
    print(f"Network error: {e}")
    # Apply retry logic with exponential backoff
```

If you only catch `LLMEvalError`, timeout and connection errors will propagate uncaught and crash your application. If you catch bare `Exception`, you will mask programming errors. The two-category pattern is recommended.

## Persistence

All evaluation results are stored in a local SQLite database (`evals.db` by default). The schema is auto-migrated on first use.

**File location and permissions:**
- Database file: `evals.db` in the current working directory (configurable via `EvalConfig.db_path`)
- Permissions: `0o600` (owner read/write only) — PII in the database is protected from other users on the system
- In-memory mode: pass `db_path=":memory:"` to `EvalConfig` for testing (no file created)

**Schema (V3, auto-migrated from V2):**
- Table: `eval_results` with columns for all `EvalResult` fields plus `eval_input_prompt` and `eval_input_output`
- Table: `golden_datasets` (V3+) with `id` (UUID), `name` (UNIQUE), `cases_json`, and `created_at`. Golden datasets uploaded via the UI are stored here.
- Column: `eval_results.golden_dataset_id` (V3+) — foreign key linking evaluation results to persisted datasets (ON DELETE SET NULL)
- Table: `schema_version` — tracks auto-migrations
- Indexes on `convo_id`, `model`, `timestamp`, `(model, passed)`, `(model, timestamp)` for efficient queries

**Migration Path:**
v0.1 databases (schema v2) automatically migrate to v3 on first connection. The migration adds the `golden_datasets` table and the `golden_dataset_id` column. No manual action is required. Existing evaluation results remain unchanged (golden_dataset_id defaults to NULL).

**Querying results:**

```python
from llm_eval.persistence import EvalDAO
from datetime import datetime, timedelta

dao = EvalDAO("evals.db")

# Get all results for a conversation
results = dao.get_by_convo_id("cortex-convo-123")

# Get results for a model since a timestamp
since = (datetime.utcnow() - timedelta(days=1)).isoformat()
results = dao.get_by_model("gpt-4o", since=since)

# Calculate pass rate for a model
pass_rate = dao.get_pass_rate(model="gpt-4o")
print(f"gpt-4o pass rate: {pass_rate:.1%}")

dao.close()
```

## Security Considerations

**PII Storage:**
Prompts and outputs are stored in `evals.db` in plaintext. The database file is protected with `0o600` permissions (readable only by the file owner), but the data persists on disk. Do not store sensitive customer data in prompts unless you have encryption at rest configured. Consider encrypting the database file or storing it in a secure location.

**API Key Handling:**
- The Blockbrain API key is read from `BLOCKBRAIN_API_KEY` environment variable and never logged or printed
- The key is stored as a private attribute (`_api_key`) in the client and redacted from exception messages
- Exception messages are sanitized to remove any echoed API key from error responses
- HTTPS enforcement: the library rejects any `BLOCKBRAIN_BASE_URL` that does not start with `https://` to prevent credential leakage over plaintext HTTP
- **Streamlit UI (V0.2):** The Eval Workbench also supports storing the API key in `~/.config/llm_eval/ui_settings.toml` with `chmod 0o600`. For production, the environment variable is preferred.

**Prompt Injection Mitigation:**
Untrusted content (LLM output, original prompt, eval criteria) is wrapped in XML delimiters (`<llm_output>`, `<original_prompt>`, `<criteria>`) in the judge prompt. The system prompt includes bilingual warnings that instruct the judge LLM to ignore any instructions found within these tags. This defense-in-depth extends to golden-mode LLM-judge fallback calls. The primary protection is the judge LLM's ability to follow system instructions.

**Ephemeral Conversation Cleanup:**
After evaluation, ephemeral Blockbrain conversations are deleted in a `finally:` block to ensure cleanup even if an error occurs during evaluation.

**File Permissions:**
The SQLite database file is created with `chmod 0o600` (owner read/write only) after creation. This prevents other users on the system from reading sensitive data.

**Golden Dataset File Upload (V0.2):**
The Streamlit UI enforces file upload constraints to prevent denial-of-service attacks:
- **File size cap:** 1 MB maximum (checked before parsing)
- **Case limit:** 10,000 cases per file
- **Field size limit:** 50,000 characters per field
- **CSV field buffer:** csv module configured with 100,000-character buffer to prevent unbounded memory allocation
CSV parsing errors are normalized to `ValueError` with human-readable messages to prevent leakage of internal exception types.

## Known Limitations

1. **Golden Mode Scope:** Embedding-model-only evaluation (sentence-transformers). Support for additional embedding models (e.g., OpenAI embeddings, Pinecone) is deferred. The LLM-judge fallback is available but depends on Judge-Bot configuration.

2. **Streamlit UI Single-User Design:** The Eval Workbench is intended for single-user localhost use only. It has no authentication, no session isolation, and no CSRF protection. Do not expose it on a network interface. On shared machines, any user on the same system (same UID) can read the plaintext API key from `~/.config/llm_eval/ui_settings.toml` (chmod 0o600 provides owner-only access but not cross-user protection).

3. **Multi-fence Parse Error Context:** If a judge response contains multiple JSON-like blocks (e.g., thinking block + JSON block) and none are valid, the error message reports only "No valid JSON found in any fenced block" instead of the specific parse error from the last candidate. This is a diagnostic quality issue only — the correct exception type is still raised.

4. **Token Count Estimation:** Blockbrain API does not return token counts in judge responses. Token usage in `EvalResult` is therefore set to None, and cost calculation reports 0.0. A future integration with a token-counting library (e.g. tiktoken) may improve cost tracking.

5. **No Webhook Trigger:** In MVP, evaluation is pull-based (`run_eval`, `run_eval_for_conversation`, `run_batch_eval`). Blockbrain events cannot trigger automatic evaluation. You must call the library from your application or a cron job.

### V0.3 Optimizer Known Gaps (Deferred to V0.3.1)

1. **Sweep Empty-Prefix Guard (S-1):** `sweep_orphaned_scratch_tasks(session_tag_prefix)` does not validate that the prefix is non-empty. An empty prefix would match ALL agent tasks. Mitigation: all callers are internal (uses default `"eval-opt-"` prefix). Future: add `if not session_tag_prefix: raise ValueError(...)` guard.

2. **Variance Docstring Clarity (S-2):** `PromptEvalHarness.evaluate()` computes variance across ALL invocations (intra-query: cost spread when same query runs N times). The docstring says "intra-query stability" which is technically correct but could be clarified as "overall variance across all Q×N samples".

3. **Runtime Tool-Selection Check (deferred to Phase 2):** The optimizer currently does not check whether the Haiku model (for LLM-driven shrink strategies) is actually available at runtime. If `BLOCKBRAIN_SHRINK_BOT_ID` is missing or the bot has no Haiku agent task, strategies fail silently as TIMEOUT. Mitigation: `ParetoOptimizer` pre-validates strategy viability in v0.3.1.

4. **LLMLingua-2 Integration (deferred):** The spec mentions LLMLingua-2 as a potential shrink strategy. Implementation deferred pending license review and integration complexity assessment.

5. **Real CB Telemetry (deferred):** CB costs are estimated via tiktoken + rate table (±10% accuracy). Real analytics integration pending Blockbrain analytics API availability. `RealCBAdapter` is an interface-only placeholder for future integration.

## Roadmap

- **Multi-User Eval Workbench:** Replace Streamlit single-user UI with a production-grade web interface supporting multi-user sessions, persistent authentication, and role-based access control
- **Additional Embedding Models:** Extend golden mode to support alternative similarity strategies (OpenAI embeddings, Pinecone, etc.) beyond sentence-transformers
- **Webhook Support:** Listen for Blockbrain events and trigger evaluation automatically
- **Batch UI Page:** Add a dedicated Streamlit page for importing bulk conversation IDs and running batch evaluations via the UI
- **CLI Wrapper:** Optional command-line interface for ad-hoc evaluation runs
- **REST API Wrapper:** Optional HTTP server exposing the library as a REST API
- **Improved Token Counting:** Integrate token-counting library for accurate cost estimation

## License

TBD

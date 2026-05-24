# LLMLingua / LLMLingua-2 / LongLLMLingua — Integration Research for eval_layer v0.3

**Date:** 2026-05-24
**Author:** research subagent
**Spec section under review:** `tasks/v0.3-prompt-tool-optimizer-design.md` §5.2 (ShrinkStrategy)
**Question:** Should LLMLingua become an additional `ShrinkStrategy` for the v0.3 Mo/Di pitch?

---

## 1. Algorithm — how each variant works

| Variant | Approach | Training? | Granularity | Question-aware? |
|---|---|---|---|---|
| **LLMLingua (v1, EMNLP'23)** | Use a small causal LM (GPT-2 / LLaMA-7B / phi-2) to compute per-token perplexity / information-entropy; drop low-information tokens iteratively in budget controller + token-level filter. Coarse "demonstration / instruction / question" partition with different budgets. | Training-free; reuses any small LM. | Token (with sentence-level coarse pass) | No |
| **LongLLMLingua (ACL'24)** | Extends v1 for RAG / long context. Question-aware coarse-to-fine: scores each document/chunk by conditional perplexity given the question, reorders to fight "lost-in-the-middle", then fine-grained token drop with dynamic per-doc ratios, plus a subsequence-recovery step. | Training-free. | Document + token | **Yes** — needs an explicit `question=` arg |
| **LLMLingua-2 (Findings ACL'24)** | Recasts compression as **extractive token classification** (keep/drop). Trains a BERT-style encoder (XLM-RoBERTa-large or mBERT) on a GPT-4-distilled MeetingBank dataset. At inference, encoder emits a `p(keep)` per token; tokens are sorted and the top-N kept until ratio target met. | **Trained** task-agnostic classifier. | Token (bidirectional context) | Optional |

Key implication for our use case: **v1 and LongLLMLingua need a causal LM at inference** (LLaMA-7B class) → heavy. **LLMLingua-2 only needs an encoder pass** through xlm-roberta-large (~560 MB) → CPU-feasible and 3–6× faster than v1.

## 2. Python package

- **Install:** `pip install llmlingua` — latest v0.2.2 (released 2024-04-09; no newer release since).
- **Python:** >=3.8.0 (compatible with our >=3.11).
- **install_requires** (from `setup.py`):
  - `transformers>=4.26.0`
  - `accelerate`
  - `torch`
  - `tiktoken`
  - `nltk`
  - `numpy`
- **Heavy transitives:** `torch` (~750 MB wheel on macOS) + `accelerate` + HF model download on first run (xlm-roberta-large: ~560 MB; LLaMA-7B: ~13 GB — we would never pull that).
- **Already in our tree?** Yes, partially. `sentence-transformers>=3.0` (already in `pyproject.toml`) pulls `torch` and `transformers` transitively. So `pip install llmlingua` adds **~30 MB of code + accelerate + tiktoken + nltk + the ~560 MB xlm-roberta model on first run**. No new CUDA toolchain required.
- **API surface (clean, one class):**

  ```python
  from llmlingua import PromptCompressor

  compressor = PromptCompressor(
      model_name="microsoft/llmlingua-2-xlm-roberta-large-meetingbank",
      use_llmlingua2=True,
      device_map="cpu",                  # or "cuda"
  )
  result = compressor.compress_prompt(
      prompt,                            # str or list[str]
      rate=0.5,                          # target keep ratio (0.5 = compress 2x)
      force_tokens=["\n", "?", ".", ":"],
      drop_consecutive=True,
  )
  # result -> {"compressed_prompt": "...", "origin_tokens": N, "compressed_tokens": M, "ratio": "2.0x", "saving": "$0.0001"}
  ```
- **Runtime cost:**
  - GPU (V100): ~0.4–0.5 s for a typical 1–2k token prompt at 2–5× ratio (paper Table 5).
  - CPU (modern x86 / Apple Silicon, no quantization): ~2–5 s per call for the same prompt; first call adds ~3 s model load. Acceptable for our K=5 parallel strategies but **noticeably slower than a Haiku call** (~600 ms via Blockbrain).
  - Memory: ~1.5 GB resident with xlm-roberta-large fp32; ~800 MB with bfloat16 if supported.

## 3. License

**MIT** (verified on the GitHub repo footer and on PyPI). Commercial-friendly, no copyleft, no attribution shipped binaries. No concern for Blockbrain/Eberspächer use.

## 4. Compression ratios reported (and quality cliff)

From the LLMLingua-2 paper (arXiv 2403.12968) and the LLMLingua landing page:

| Benchmark | Ratio | Quality vs. baseline | Notes |
|---|---|---|---|
| MeetingBank (in-domain QA) | 3.1× | 86.92 EM vs. 87.75 EM baseline (**−0.83 pp**) | Best-case |
| MeetingBank summary | 3.1× | 17.37 BLEU vs. 22.34 (**−5.0 BLEU**) | Summaries hurt more than QA |
| LongBench / ZeroSCROLLS (out-of-domain) | 5× | 39.1 avg vs. ~38–40 baseline | Roughly neutral, beats Selective-Context (24.8) and v1 LLMLingua significantly |
| GSM8K (CoT, v1 LLMLingua) | 14× | 77.79% vs. 78.85% (**−1.06 pp**) | Cherry-picked best case widely cited |
| v1 LLMLingua headline | up to **20×** | "minimal loss" — marketing | Real production sweet spot is **2–5×** |

**Quality cliff:** plateau then drop. The Transparency FAQ explicitly notes "may struggle to perform well at particularly high compression ratios, especially when the original prompts are already quite short." Survey paper (arXiv 2410.12388) confirms: above ~6–8× the variance across runs explodes and instruction-following tasks degrade sharply. **2–5× is the production-safe band; 10×+ is benchmark-only.**

## 5. Failure modes

Confirmed and likely failure modes for our v0.3 use case:

1. **Structured syntax (JSON / XML / Markdown tables):** LLMLingua-2 is extractive at token level. It will happily drop closing braces, commas, or table separators if they have low `p(keep)`. The `force_tokens` API helps (we can pass `["{", "}", "[", "]", ",", ":"]`) but is hand-tuned and brittle.
2. **Code blocks:** Same as above. The repo's own `examples/Code.ipynb` only attempts compression of *natural-language explanations around* code, not the code itself. Don't compress code.
3. **Strict instruction-following / system prompts:** The Transparency FAQ flags "instruction module exhibits high sensitivity to compression." Critical imperatives ("must", "never", negations) can be dropped. This is the **highest-risk** failure for our prompt-optimizer demo — the Pareto-front quality filter would catch it, but variants would mostly fail.
4. **Few-shot examples:** Mixed. v1 LLMLingua's "demonstration partition" was *designed* for this (its 20× headline was on few-shot). LLMLingua-2 is weaker here because it lacks the partitioned budget controller — it treats all tokens uniformly.
5. **Short prompts (<200 tokens):** Quality drops disproportionately; not worth compressing.
6. **Non-English / mixed-language prompts:** xlm-roberta-large is multilingual, so OK for German prompts (relevant for Eberspächer). mBERT variant if even more conservative.
7. **Token boundaries diverge from target LLM's tokenizer:** xlm-roberta uses SentencePiece; the Blockbrain AUT (Anthropic / OpenAI) uses BPE. The compressed string is decoded back to text and re-tokenized downstream — usually fine, but small ratio drift (±10%) compared to the stated `rate=`.

## 6. Integration cost into eval_layer v0.3

**Effort: S–M (≈ half a day for a single strategy, plus ~2h tests).**

What ships:

1. New optional extra in `pyproject.toml`:
   ```toml
   [project.optional-dependencies]
   llmlingua = ["llmlingua>=0.2.2,<0.3"]
   ```
2. New strategy class:
   ```python
   # llm_eval/optimizer/strategies.py (additions)

   @dataclass
   class LLMLinguaShrink:
       name: str = "LLMLinguaCompress"
       deterministic: bool = True   # given same model + rate + seed
       rate: float = 0.6            # keep 60% of tokens
       _compressor: Any = field(default=None, init=False, repr=False)

       def apply(self, text: str, shrink_llm: BlockbrainClient | None = None) -> str:
           if self._compressor is None:
               from llmlingua import PromptCompressor  # lazy import
               self._compressor = PromptCompressor(
                   model_name="microsoft/llmlingua-2-xlm-roberta-large-meetingbank",
                   use_llmlingua2=True,
                   device_map="cpu",
               )
           out = self._compressor.compress_prompt(
               text,
               rate=self.rate,
               force_tokens=["\n", "{", "}", "[", "]", ",", ":", '"'],
               drop_consecutive=True,
           )
           compressed = out["compressed_prompt"]
           return compressed if len(compressed) < len(text) else text
   ```
3. Strategy is **deterministic** → reproducible; doesn't count against the Haiku CB budget. The optimizer's existing Pareto filter will reject the variant automatically if it crashes quality.
4. First-run cost: ~560 MB download to `~/.cache/huggingface`. Document in README; ship a `--prewarm` hook in the Streamlit page to pull the model before the live demo.
5. Tests: `test_strategies.py::test_llmlingua_shrink_compresses_long_text` — feed a 2k-token prompt, assert `len(output) < len(input)`, assert idempotence on retry. Skip with `pytest.importorskip("llmlingua")` so the test suite still passes without the extra installed.

**Demo risk: MEDIUM.**

- (+) Killer story: "we even integrated Microsoft Research's prompt compressor — and the Pareto front automatically picks LLM-rewrite *or* LLMLingua depending on which preserves quality cheaper. Adversarial selection over multiple compression families."
- (+) Strategy is deterministic → predictable demo behavior.
- (−) Model download wedges a clean-venv first run. Pre-warm is mandatory.
- (−) On Mo/Di morning a torch / accelerate install hiccup on the demo machine would brick the whole pitch. Keep behind the optional extra.
- (−) LLMLingua's output is often *not human-readable* (drops articles, prepositions). The side-by-side diff in the UI will look weird; we should label this strategy clearly so the audience doesn't think the optimizer "broke" the prompt.

## 7. Recommendation

**DEFER to Phase 2 (target 2026-06-15), with a stub interface stub landing in v0.3.**

Reasoning:

- v0.3 ships Mo/Di. The five existing strategies (1 deterministic + 4 Haiku-rewrites) already cover the demo storyline and produce the ≥30% CB-reduction success criterion (§2 of the spec). LLMLingua adds **breadth, not depth**, and any of: torch wheel issue, HF download throttle, xlm-roberta cold-load >10 s, would tank the live pitch.
- LLMLingua-2 is **complementary, not redundant** — it's deterministic and operates at a different granularity than the LLM-rewrite strategies. That makes it a genuinely interesting Phase-2 add: it would *enrich* the Pareto front rather than dominate it.
- Adding it post-pitch lets us frame it as a deliberate roadmap item ("Phase 2: bring in Microsoft's LLMLingua-2 as an additional adversary on the Pareto front") rather than rushing the integration.

**Phase-2 acceptance criteria for the integration:**
1. Lazy-imported optional dep; suite passes without `llmlingua` installed.
2. Pre-warm UI button or autostart on page load.
3. Two strategies: `LLMLinguaShrink(rate=0.7)` (conservative) and `LLMLinguaShrink(rate=0.5)` (aggressive). Let the Pareto front pick.
4. README section explicitly documenting failure modes (§5 above).
5. Integration test that runs end-to-end against MeetingBank-style and code-heavy prompts to prove the Pareto filter correctly rejects the latter.

---

## ≤300-word summary

**Recommendation: DEFER to Phase 2.** Do not ship LLMLingua in v0.3.

**Why not v0.3:** Mo/Di demo risk outweighs the marginal optimizer-quality gain. LLMLingua-2 needs a ~560 MB xlm-roberta-large download, ~1.5 GB resident RAM, and a torch/accelerate install path. A cold-venv first-run failure on the demo machine would brick the pitch. Our five existing strategies already meet the ≥30% CB-reduction success criterion.

**Why Phase 2 is the right home:** LLMLingua-2 is genuinely complementary — deterministic, token-level, trained classifier — orthogonal to our LLM-rewrite strategies. It enriches the Pareto front rather than duplicating it. License is MIT (commercial-friendly). API is a clean one-class import (`PromptCompressor.compress_prompt(text, rate=0.5)`). Production-safe compression band is 2–5× with ~1–5 pp quality drop; 10–20× headline numbers are benchmark cherry-picks.

**Known failure modes to design around:** drops closing braces in JSON, breaks code blocks, sensitive to instruction-imperatives ("must", "never"), weak on short prompts (<200 tok), weaker than v1 on few-shot. The Pareto-front quality filter will catch these automatically, but variants would mostly fail on structured/code prompts → wasted iterations.

**Phase-2 integration sketch (~half day + 2h tests):**
1. Add `llmlingua>=0.2.2` as optional extra in `pyproject.toml`.
2. New `LLMLinguaShrink` dataclass conforming to `ShrinkStrategy` protocol; lazy-import inside `apply()`; cache `PromptCompressor` on the instance; pass `force_tokens=["\n","{","}","[","]",",",":",'"']`.
3. Ship at two rates (0.7 conservative, 0.5 aggressive) — let the Pareto front choose.
4. Streamlit pre-warm hook to download the model before live runs.
5. README + tests with `pytest.importorskip("llmlingua")` so the base suite stays green without the extra.

No action required in v0.3. Add a one-line bullet to the Phase-2 §12 roadmap in the design doc.

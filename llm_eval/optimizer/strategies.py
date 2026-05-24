"""Shrink strategies used by the ParetoOptimizer.

Each strategy takes a baseline text and produces a candidate variant.
Deterministic strategies do not need an LLM. LLM-driven strategies use
Haiku 4.5 through the supplied BlockbrainClient.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol, TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from llm_eval.blockbrain_client import BlockbrainClient


class ShrinkStrategy(Protocol):
    name: str
    deterministic: bool

    def apply(self, text: str, llm: "BlockbrainClient | None") -> str: ...


@dataclass(frozen=True)
class CompressMarkup:
    name: str = "compress_markup"
    deterministic: bool = True

    def apply(self, text: str, llm: "BlockbrainClient | None" = None) -> str:
        # 1. Strip trailing whitespace per line.
        lines = [line.rstrip() for line in text.split("\n")]
        # 2. Collapse runs of blank lines to a single blank.
        out_lines: list[str] = []
        prev_blank = False
        for line in lines:
            if line == "":
                if not prev_blank:
                    out_lines.append("")
                prev_blank = True
            else:
                # 3. Collapse internal multi-spaces to single spaces.
                out_lines.append(re.sub(r" {2,}", " ", line))
                prev_blank = False
        result = "\n".join(out_lines)
        # 4. Never grow.
        return result if len(result) <= len(text) else text


_SHRINK_INSTRUCTIONS = {
    "remove_examples": (
        "Remove all illustrative examples while preserving every instruction and "
        "constraint. Keep response under 95% of the original character count."
    ),
    "drop_politeness": (
        "Remove conversational softeners (please, kindly, thanks, would you) "
        "without altering meaning. Keep the imperative tone."
    ),
    "use_shorthand": (
        "Rewrite using concise technical phrasing. Preserve every rule and "
        "constraint. Do not add new content."
    ),
    "strip_rationale": (
        "Remove explanatory 'because' clauses and motivational asides from "
        "instructions. Keep the imperatives and constraints intact."
    ),
}


@dataclass(frozen=True)
class _LLMShrinker:
    """Common implementation for LLM-driven strategies."""
    name: str
    deterministic: bool = False

    def apply(self, text: str, llm: "BlockbrainClient | None") -> str:
        if llm is None:
            return text
        instruction = _SHRINK_INSTRUCTIONS[self.name]
        try:
            candidate = llm.run_shrink_prompt(instruction=instruction, content=text)
        except Exception:
            # On any LLM failure, return the baseline (no-op).
            return text
        if not isinstance(candidate, str) or len(candidate) > len(text):
            return text
        return candidate


@dataclass(frozen=True)
class RemoveExamples(_LLMShrinker):
    name: str = "remove_examples"


@dataclass(frozen=True)
class DropPoliteness(_LLMShrinker):
    name: str = "drop_politeness"


@dataclass(frozen=True)
class UseShorthand(_LLMShrinker):
    name: str = "use_shorthand"


@dataclass(frozen=True)
class StripRationale(_LLMShrinker):
    name: str = "strip_rationale"


def default_strategies() -> list[ShrinkStrategy]:
    """The 5 strategies enabled by default in the ParetoOptimizer."""
    return [
        CompressMarkup(),
        RemoveExamples(),
        DropPoliteness(),
        UseShorthand(),
        StripRationale(),
    ]

"""Pareto-front filtering for (quality, cost) variants.

A variant V dominates W iff
    V.score >= W.score  AND  V.cost <= W.cost
    AND (V.score > W.score OR V.cost < W.cost)
i.e. at least as good on both axes and strictly better on at least one.

Ties (identical (score, cost)) are mutually non-dominating; both are kept.
"""
from __future__ import annotations

from llm_eval.optimizer.types import Variant


def _dominates(a: Variant, b: Variant) -> bool:
    no_worse = a.score >= b.score and a.cost <= b.cost
    strictly_better = a.score > b.score or a.cost < b.cost
    return no_worse and strictly_better


def pareto_front(variants: list[Variant]) -> list[Variant]:
    """Return the subset of variants on the Pareto front, preserving input order."""
    return [
        v for i, v in enumerate(variants)
        if not any(_dominates(other, v) for j, other in enumerate(variants) if j != i)
    ]

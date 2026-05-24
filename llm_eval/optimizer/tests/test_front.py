"""Tests for Pareto-front filtering (Phase 2)."""
from llm_eval.optimizer.front import pareto_front
from llm_eval.optimizer.types import Variant


def _v(score: float, cost: int, name: str = "x") -> Variant:
    return Variant(text=name, score=score, cost=cost, strategy=name, iter=1)


def test_empty_list_returns_empty():
    assert pareto_front([]) == []


def test_single_point_returns_itself():
    v = _v(0.9, 100, "a")
    assert pareto_front([v]) == [v]


def test_strictly_dominated_dropped():
    # B is strictly worse than A (lower score AND higher cost)
    a = _v(0.9, 100, "a")
    b = _v(0.7, 120, "b")
    front = pareto_front([a, b])
    assert a in front
    assert b not in front


def test_non_dominating_points_kept():
    # Higher quality but more expensive (a) vs lower quality but cheaper (b)
    a = _v(0.95, 200, "a")
    b = _v(0.80, 100, "b")
    front = pareto_front([a, b])
    assert set(v.strategy for v in front) == {"a", "b"}


def test_ties_kept_both_in_input_order():
    a = _v(0.85, 100, "a")
    b = _v(0.85, 100, "b")
    front = pareto_front([a, b])
    assert front == [a, b]


def test_complex_front_filters_correctly():
    points = [
        _v(0.88, 180, "baseline"),     # may or may not be on front
        _v(0.86, 120, "a"),            # likely on front
        _v(0.87, 160, "b"),            # check vs baseline & a
        _v(0.84, 130, "c"),            # likely dominated by a (0.86, 120)
        _v(0.75, 140, "d"),            # likely dominated by a
        _v(0.88, 175, "e"),            # e cheaper at same quality, so e dominates baseline
    ]
    front = pareto_front(points)
    names = {v.strategy for v in front}
    # e dominates baseline (same score, cheaper)
    assert "baseline" not in names
    # a (0.86, 120) and e (0.88, 175) both non-dominating relative to each other
    assert "a" in names
    assert "e" in names
    # b (0.87, 160): a has lower cost but lower quality (non-dominating);
    # e has higher quality and higher cost (non-dominating). So b stays.
    assert "b" in names
    # c (0.84, 130) is dominated by a (0.86, 120) — lower score AND higher cost
    assert "c" not in names
    # d (0.75, 140) dominated by a (0.86, 120)
    assert "d" not in names

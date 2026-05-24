"""Tests for the failure_badge() and failure_badge_legend() helpers.

SECONDARY-FIX 5: These functions were extracted from 6_Prompt_Optimizer.py
(where they were untestable) into optimizer_widgets.py (pure, importable).

Tests verify all 6 FailureReason values produce the expected [LABEL] emoji output.
"""
from __future__ import annotations

import pytest

from llm_eval.optimizer.types import FailureReason
from llm_eval_ui.optimizer_widgets import failure_badge, failure_badge_legend


class TestFailureBadgeAllReasons:
    """All 6 FailureReason values must map to a predictable [LABEL] emoji string."""

    @pytest.mark.parametrize(
        "reason, expected_label, expected_emoji_part",
        [
            (FailureReason.AGENT_LOW_QUALITY, "[QUALITY]", None),
            (FailureReason.JUDGE_UNKNOWN,     "[UNKNOWN]", "❓"),
            (FailureReason.NETWORK,           "[NET]",     None),
            (FailureReason.TIMEOUT,           "[TIMEOUT]", "⏱"),
            (FailureReason.BAD_SPEC,          "[SPEC]",    None),
            (FailureReason.MIN_INFO_DENSITY,  "[DENSITY]", None),
        ],
    )
    def test_failure_badge_label_present(
        self, reason: FailureReason, expected_label: str, expected_emoji_part: str | None
    ) -> None:
        """failure_badge(reason.value) returns a string containing the expected label tag."""
        result = failure_badge(reason.value)
        assert expected_label in result, (
            f"Expected label {expected_label!r} in badge for {reason.value!r}, got {result!r}"
        )
        if expected_emoji_part is not None:
            assert expected_emoji_part in result, (
                f"Expected emoji {expected_emoji_part!r} in badge for {reason.value!r}, got {result!r}"
            )

    def test_failure_badge_unknown_reason_falls_back_gracefully(self) -> None:
        """An unrecognised reason returns a non-empty fallback badge."""
        result = failure_badge("completely_unknown_reason_xyz")
        assert result.startswith("[")
        assert len(result) > 2

    def test_failure_badge_all_six_reasons_produce_distinct_labels(self) -> None:
        """Each FailureReason value produces a distinct badge string."""
        badges = [failure_badge(r.value) for r in FailureReason]
        assert len(set(badges)) == len(FailureReason), (
            f"Expected {len(FailureReason)} distinct badge strings, got duplicates: {badges}"
        )


class TestFailureBadgeLegend:
    """failure_badge_legend() must return exactly 6 entries (one per FailureReason)."""

    def test_legend_returns_all_six_entries(self) -> None:
        """failure_badge_legend() returns exactly 6 (reason, label, emoji) tuples."""
        entries = failure_badge_legend()
        assert len(entries) == len(FailureReason), (
            f"Expected {len(FailureReason)} legend entries, got {len(entries)}: {entries}"
        )

    def test_legend_entries_are_three_tuples(self) -> None:
        """Each legend entry is a (reason_value, label_tag, emoji) 3-tuple."""
        for entry in failure_badge_legend():
            assert len(entry) == 3, f"Expected 3-tuple, got: {entry}"
            reason_val, label, emoji = entry
            assert isinstance(reason_val, str) and reason_val
            assert label.startswith("[") and label.endswith("]"), (
                f"Label tag should be [TAG], got: {label!r}"
            )
            assert isinstance(emoji, str) and emoji

    def test_legend_covers_all_failure_reason_values(self) -> None:
        """All FailureReason.value strings appear in the legend."""
        legend_reasons = {entry[0] for entry in failure_badge_legend()}
        expected = {r.value for r in FailureReason}
        assert legend_reasons == expected, (
            f"Legend missing: {expected - legend_reasons}; unexpected: {legend_reasons - expected}"
        )

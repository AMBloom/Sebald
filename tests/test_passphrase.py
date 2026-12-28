"""Unit tests for the zero-dependency offline passphrase strength estimator."""

from __future__ import annotations

import pytest

from sebald_core import WEAK_SCORE_THRESHOLD, estimate_passphrase_strength


@pytest.mark.parametrize(
    ("pw", "expected_tier"),
    [
        ("", "empty"),
        ("   \t\n  ", "empty"),
        ("password123", "deficient"),
        ("correct horse", "deficient"),
        ("correct horse battery staple", "deficient"),
        ("sebald2026", "deficient"),
        ("alpha beta gamma", "deficient"),
        ("abcd1234efgh", "deficient"),
        ("winter2024!", "deficient"),
        ("aaaabbbbccccdddd", "deficient"),
        ("🔐🔐🔐🔐", "deficient"),
        ("🔐🌙-harbor-lantern-cedar", "marginal"),
        ("abcabcabcabc", "deficient"),
        ("qwertyuiop12", "deficient"),
    ],
)
def test_weak_passphrases_classified_weak(pw: str, expected_tier: str) -> None:
    res = estimate_passphrase_strength(pw)
    assert res.is_weak is True
    assert res.tier == expected_tier
    assert res.guidance
    # Never echo input passphrase or expose a numeric score attribute
    assert not hasattr(res, "score")
    if pw.strip():
        assert pw not in res.label
        assert all(pw not in tip for tip in res.guidance)


@pytest.mark.parametrize(
    ("pw", "expected_tier"),
    [
        ("harbor lantern cedar quill", "acceptable"),
        ("harbor-lantern-shadow-compass", "acceptable"),
        ("harbor-lantern-cedar-ink", "acceptable"),
        ("K9!vQ2#mZ7&rL4@x", "acceptable"),
        ("Vesper-7-Harbor-Quill-9!", "acceptable"),
        ("🔐🌙-harbor-lantern-cedar-ink", "resolute"),
        ("ridge-observatory-beacon-key", "acceptable"),
        ("harbor-lantern-sentinel-bell", "acceptable"),
    ],
)
def test_strong_passphrases_classified_acceptable_or_resolute(
    pw: str, expected_tier: str
) -> None:
    res = estimate_passphrase_strength(pw)
    assert res.is_weak is False
    assert res.tier == expected_tier
    assert res.guidance == ()
    assert not hasattr(res, "score")


def test_weak_threshold_constant() -> None:
    assert WEAK_SCORE_THRESHOLD == 55


def test_whitespace_excluded_from_symbol_class() -> None:
    # 4 lowercase words separated by spaces: 1 class (0 pts) + len>=24 (38) + 4w>=4avg (28) = 66
    res = estimate_passphrase_strength("harbor lantern cedar quill")
    assert res.tier == "acceptable"
    assert res.is_weak is False
    # 3 lowercase words separated by spaces: 1 class (0 pts) + len 16 (28) = 28..35 range -> weak
    weak = estimate_passphrase_strength("alpha beta gamma")
    assert weak.is_weak is True

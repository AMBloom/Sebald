"""Tests for lexicon integrity, SHA-256 verification, and Fisher-Yates permutation."""

from __future__ import annotations

import re

import pytest

from sebald_core.errors import ConfigError
from sebald_core.lexicon import (
    LEXICON_SIZE,
    LEXICON_V1_SHA256,
    compute_lexicon_sha256,
    load_lexicon,
    permute_lexicon,
    verify_lexicon_words,
)


def test_lexicon_count_regex_uniqueness_sorted_and_checksum() -> None:
    words = load_lexicon()
    assert len(words) == LEXICON_SIZE == 2048
    assert len(set(words)) == LEXICON_SIZE
    assert list(words) == sorted(words)
    assert all(re.fullmatch(r"[a-z]+", w) for w in words)
    assert compute_lexicon_sha256(words) == LEXICON_V1_SHA256


def test_lexicon_tamper_raises_config_error() -> None:
    words = list(load_lexicon())
    words[0] = "aaaaaa"
    with pytest.raises(ConfigError):
        verify_lexicon_words(tuple(words))


def test_fisher_yates_deterministic_bijective_and_key_sensitive() -> None:
    base = load_lexicon()
    perm_a1, inv_a1 = permute_lexicon(b"\x01" * 32, base)
    perm_a2, inv_a2 = permute_lexicon(b"\x01" * 32, base)
    perm_b, _ = permute_lexicon(b"\x02" * 32, base)

    assert perm_a1 == perm_a2
    assert inv_a1 == inv_a2
    assert perm_a1 != perm_b
    assert perm_a1 != base
    assert len(perm_a1) == LEXICON_SIZE
    assert set(perm_a1) == set(base)
    for idx, word in enumerate(perm_a1):
        assert inv_a1[word] == idx

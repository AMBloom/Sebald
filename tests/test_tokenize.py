"""Tests for the canonical copy-paste tokenizer."""

from __future__ import annotations

from sebald_core.tokenize import normalize_text, tokenize


def test_whitespace_crlf_tabs_and_nbsp_collapsed() -> None:
    raw = "  The\r\nledger\t\tremained\u00a0quiet.  "
    assert tokenize(raw) == ["the", "ledger", "remained", "quiet"]


def test_smart_quotes_and_dashes_canonicalized() -> None:
    assert tokenize("archival\u2014notes") == ["archival", "notes"]
    assert tokenize("archival \u2013 notes") == ["archival", "notes"]
    assert tokenize("archival--notes") == ["archival", "notes"]
    assert tokenize("\u2018lantern\u2019") == ["lantern"]
    assert tokenize("\u201cfolio,\u201d") == ["folio"]


def test_contraction_keeps_internal_apostrophe() -> None:
    assert tokenize("don\u2019t") == ["don't"]
    assert tokenize("don't") == ["don't"]
    assert tokenize("'don\u2019t,'") == ["don't"]


def test_invisible_chars_stripped() -> None:
    assert tokenize("lan\u00adtern\u200b \ufeffarchive\u200d") == ["lantern", "archive"]


def test_accented_letters_preserved_while_edge_punct_stripped() -> None:
    assert tokenize("(\u00c9tude, \u00e9clair!)") == ["\u00e9tude", "\u00e9clair"]
    assert tokenize("caf\u00e9\u2014noir") == ["caf\u00e9", "noir"]


def test_normalize_text_empty_and_punct_only() -> None:
    assert normalize_text("   \r\n\t  ") == ""
    assert tokenize("... *** \u2014") == []

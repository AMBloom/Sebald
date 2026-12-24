"""Canonical copy-paste-safe normalizer and tokenizer shared by encoder and decoder."""

from __future__ import annotations

import re
import unicodedata

_INVISIBLE_CHARS = str.maketrans(
    {
        "\u00ad": None,  # soft hyphen
        "\u200b": None,  # zero-width space
        "\u200c": None,  # zero-width non-joiner
        "\u200d": None,  # zero-width joiner
        "\ufeff": None,  # byte order mark
    }
)

_QUOTE_AND_DASH_MAP = str.maketrans(
    {
        "\u2018": "'",  # left single quotation mark
        "\u2019": "'",  # right single quotation mark
        "\u201a": "'",  # single low-9 quotation mark
        "\u201b": "'",  # single high-reversed-9 quotation mark
        "\u2032": "'",  # prime
        "\u201c": '"',  # left double quotation mark
        "\u201d": '"',  # right double quotation mark
        "\u201e": '"',  # double low-9 quotation mark
        "\u201f": '"',  # double high-reversed-9 quotation mark
        "\u2033": '"',  # double prime
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2012": "-",  # figure dash
        "\u2013": "-",  # en dash
        "\u2014": "-",  # em dash
        "\u2015": "-",  # horizontal bar
        "\u2212": "-",  # minus sign
    }
)

_DASH_RUN_RE = re.compile(r"-+")
_WHITESPACE_RE = re.compile(r"\s+")


def _is_punct_or_symbol(ch: str) -> bool:
    """Return True if ``ch`` belongs to a Unicode Punctuation (P*) or Symbol (S*) category."""
    cat = unicodedata.category(ch)
    return cat[0] in ("P", "S")


def _strip_edge_punct_and_symbols(token: str) -> str:
    """Strip only leading/trailing Unicode punctuation and symbol characters.

    Preserves internal apostrophes (contractions) and accented letters for
    future Custom Cover prose while keeping ASCII codeword tokenization exact.
    """
    start = 0
    end = len(token)
    while start < end and _is_punct_or_symbol(token[start]):
        start += 1
    while end > start and _is_punct_or_symbol(token[end - 1]):
        end -= 1
    return token[start:end]


def normalize_text(text: str) -> str:
    """Apply canonical copy-paste normalization: NFKC, smart quotes/dashes, dash-to-space, whitespace collapse."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.translate(_INVISIBLE_CHARS)
    normalized = normalized.translate(_QUOTE_AND_DASH_MAP)
    normalized = _DASH_RUN_RE.sub(" ", normalized)
    normalized = _WHITESPACE_RE.sub(" ", normalized).strip()
    return normalized


def tokenize(text: str) -> list[str]:
    """Normalize and split text into canonical lowercased tokens.

    Deterministic rules:
    - Hyphens/dashes map to spaces so ``archival—notes`` == ``archival — notes`` == ``archival--notes``.
    - Internal apostrophes remain inside a single token (``don't`` stays ``don't``).
    - Only leading/trailing Unicode punctuation and symbol characters are stripped per token.
    """
    normalized = normalize_text(text)
    if not normalized:
        return []

    tokens: list[str] = []
    for raw in normalized.split(" "):
        cleaned = _strip_edge_punct_and_symbols(raw).lower()
        if cleaned:
            tokens.append(cleaned)
    return tokens

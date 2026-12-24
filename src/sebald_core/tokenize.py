"""Canonical copy-paste-safe normalizer and tokenizer shared by encoder and decoder."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from sebald_core.errors import SebaldVerificationError

BODY_START_MARKER: str = "--- BEGIN DISPATCH BODY ---"
BODY_END_MARKER: str = "--- END DISPATCH BODY ---"

_BODY_START_RE = re.compile(r"^\s*-{2,}\s*begin\s+dispatch\s+body\s*-{2,}\s*$", re.IGNORECASE)
_BODY_END_RE = re.compile(r"^\s*-{2,}\s*end\s+dispatch\s+body\s*-{2,}\s*$", re.IGNORECASE)

_INVISIBLE_CHARS = str.maketrans(
    {
        "\u00ad": None,  # soft hyphen
        "\u200b": None,  # zero-width space
        "\u200c": None,  # zero-width non-joiner
        "\u200d": None,  # zero-width joiner
        "\ufeff": None,  # byte order mark
    }
)

_DASH_MAP = str.maketrans(
    {
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2012": "-",  # figure dash
        "\u2013": "-",  # en dash
        "\u2014": "-",  # em dash
        "\u2015": "-",  # horizontal bar
        "\u2212": "-",  # minus sign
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
_SPAN_CHUNK_RE = re.compile(r"[^\s-]+")


@dataclass(frozen=True, slots=True)
class TokenSpan:
    """Canonical lowercased token and its exact ``[start, end)`` span in cover text."""

    token: str
    start: int
    end: int


def extract_dispatch_body(text: str) -> str:
    """Extract the tokenized body between canonical boundary markers when present.

    - If neither marker appears, returns ``text`` unchanged (supports body-only
      paste, Sprint 1 ``0x00`` Neutral Archival Prose, and unframed ``0xFE``).
    - If exactly one begin marker and one end marker appear in order, returns
      the lines strictly between them.
    - Any malformed, partial, reversed, or duplicate markers raise the unified
      ``SebaldVerificationError("Verification failed.")`` with ``from None``.
    """
    normalized_lines_text = (
        unicodedata.normalize("NFKC", text)
        .translate(_INVISIBLE_CHARS)
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )
    lines = normalized_lines_text.split("\n")

    start_indices: list[int] = []
    end_indices: list[int] = []
    for idx, line in enumerate(lines):
        probe = line.translate(_DASH_MAP)
        if _BODY_START_RE.match(probe):
            start_indices.append(idx)
        if _BODY_END_RE.match(probe):
            end_indices.append(idx)

    if not start_indices and not end_indices:
        return text

    if len(start_indices) != 1 or len(end_indices) != 1:
        raise SebaldVerificationError() from None

    start_idx = start_indices[0]
    end_idx = end_indices[0]
    if end_idx <= start_idx:
        raise SebaldVerificationError() from None

    return "\n".join(lines[start_idx + 1 : end_idx])


def normalize_cover_text(text: str) -> str:
    """NFKC-normalize and strip invisible characters prior to span-based cover weaving."""
    return unicodedata.normalize("NFKC", text).translate(_INVISIBLE_CHARS)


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


def tokenize_with_spans(text: str) -> list[TokenSpan]:
    """Return canonical lowercased tokens with exact spans inside ``normalize_cover_text(text)``.

    Guarantees ``[s.token for s in tokenize_with_spans(t)] == tokenize(t)`` for
    all Unicode inputs including ligatures, combining marks, fullwidth hyphens,
    smart quotes, and invisible characters.
    """
    cleaned = normalize_cover_text(text)
    if not cleaned:
        return []

    mapped = cleaned.translate(_QUOTE_AND_DASH_MAP)
    spans: list[TokenSpan] = []
    for match in _SPAN_CHUNK_RE.finditer(mapped):
        start, end = match.span()
        while start < end and _is_punct_or_symbol(mapped[start]):
            start += 1
        while end > start and _is_punct_or_symbol(mapped[end - 1]):
            end -= 1
        if start < end:
            spans.append(TokenSpan(token=mapped[start:end].lower(), start=start, end=end))
    return spans

"""Carrier protocol, shared word-slot weaving, and body boundary framing."""

from __future__ import annotations

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from sebald_core.crypto import PROTOCOL_VERSION_V2
from sebald_core.tokenize import BODY_END_MARKER, BODY_START_MARKER

_ALPHA_WORD_RE = re.compile(r"^[A-Za-z]+$")


@dataclass(frozen=True, slots=True)
class CarrierInfo:
    """Metadata exposed by every registered Sebald 2.0 carrier."""

    carrier_id: int
    slug: str
    name: str
    description: str
    aesthetic_tags: tuple[str, ...]
    requires_cover_text: bool = False
    protocol_version: int = PROTOCOL_VERSION_V2


class Carrier(Protocol):
    """Protocol implemented by every Sebald 2.0 media-format carrier."""

    info: CarrierInfo

    def render(
        self,
        slot_map: Mapping[int, str],
        *,
        cover_text: str | None = None,
        rng: random.Random | None = None,
        version: int = PROTOCOL_VERSION_V2,
    ) -> str:
        """Render ``slot_map`` codewords into formatted carrier prose."""
        ...


def validate_word_pool(*groups: Sequence[tuple[str, ...]]) -> None:
    """Ensure every curated filler token is strictly alphabetic ASCII (``^[A-Za-z]+$``)."""
    for group in groups:
        for clause in group:
            for word in clause:
                if not _ALPHA_WORD_RE.fullmatch(word):
                    raise ValueError(f"Non-alphabetic filler word detected: {word!r}")


def weave_tokens(
    slot_map: Mapping[int, str],
    opening_seeds: Sequence[tuple[str, ...]],
    clauses: Sequence[tuple[str, ...]],
    *,
    rng: random.Random | None = None,
) -> list[str]:
    """Generate filler tokens and overlay ``slot_map`` codewords at exact 0-based indices."""
    if not slot_map:
        raise ValueError("slot_map must not be empty.")

    gen = random.SystemRandom() if rng is None else rng
    last_slot = max(slot_map)
    trailing_words = gen.randint(4, 8)
    total_words = last_slot + 1 + trailing_words

    stream: list[str] = list(gen.choice(opening_seeds))
    while len(stream) < total_words:
        stream.extend(gen.choice(clauses))
    words = stream[:total_words]

    for pos, codeword in slot_map.items():
        words[pos] = codeword
    return words


def format_prose_paragraphs(
    words: Sequence[str],
    *,
    rng: random.Random | None = None,
    sentence_range: tuple[int, int] = (13, 20),
    paragraph_range: tuple[int, int] = (3, 5),
) -> str:
    """Format a flat word list into punctuated sentences and paragraphs without altering token count."""
    if not words:
        return ""

    gen = random.SystemRandom() if rng is None else rng
    min_sent, max_sent = sentence_range
    min_para, max_para = paragraph_range

    sentences: list[str] = []
    idx = 0
    while idx < len(words):
        remaining = len(words) - idx
        if remaining <= max_sent + 1:
            chunk = words[idx:]
            idx = len(words)
        else:
            length = gen.randint(min_sent, max_sent)
            chunk = words[idx : idx + length]
            idx += length

        formatted = [chunk[0].capitalize()]
        comma_pos = gen.randint(5, 8) if len(chunk) >= 12 else -1
        for offset, word in enumerate(chunk[1:], start=1):
            if offset == comma_pos:
                formatted[-1] = formatted[-1] + ","
            formatted.append(word)
        sentences.append(" ".join(formatted) + ".")

    paragraphs: list[str] = []
    p_idx = 0
    while p_idx < len(sentences):
        p_len = gen.randint(min_para, max_para)
        paragraphs.append(" ".join(sentences[p_idx : p_idx + p_len]))
        p_idx += p_len

    return "\n\n".join(paragraphs)


def frame_document(
    header_lines: Sequence[str],
    body_text: str,
    footer_lines: Sequence[str],
) -> str:
    """Wrap ``body_text`` strictly between canonical markers with chrome outside."""
    parts: list[str] = []
    if header_lines:
        parts.append("\n".join(header_lines))
        parts.append("")
    parts.append(BODY_START_MARKER)
    parts.append(body_text)
    parts.append(BODY_END_MARKER)
    if footer_lines:
        parts.append("")
        parts.append("\n".join(footer_lines))
    return "\n".join(parts)

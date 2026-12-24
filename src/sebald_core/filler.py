"""Neutral Sprint 1 archival prose generator (carrier_id = 0x00).

Every filler word is strictly alphabetic ASCII (``^[A-Za-z]+$``) with zero
contractions, zero apostrophes, zero hyphens, and zero abbreviations so filler
never shifts a codeword slot index.
"""

from __future__ import annotations

import random
import re
from collections.abc import Mapping

_ALPHA_WORD_RE = re.compile(r"^[A-Za-z]+$")

# Neutral mid-century archival prose pool (strictly alphabetic, zero contractions/hyphens).
_ARCHIVAL_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "the", "ledger", "remained", "beside", "the", "east", "window", "throughout",
        "the", "quiet", "morning", "inspection",
    ),
    (
        "clerks", "recorded", "each", "numbered", "folder", "in", "slate", "ink",
        "before", "locking", "the", "upper", "drawer",
    ),
    (
        "a", "faint", "barometric", "shift", "crossed", "the", "harbor", "basin",
        "during", "the", "afternoon", "watch",
    ),
    (
        "the", "catalog", "committee", "reviewed", "duplicate", "receipts", "under",
        "dim", "brass", "lamps", "near", "closing", "hour",
    ),
    (
        "several", "canvas", "folios", "awaited", "indexing", "along", "the", "north",
        "gallery", "shelving",
    ),
    (
        "correspondence", "from", "the", "maritime", "office", "arrived", "sealed",
        "inside", "unbleached", "linen", "envelopes",
    ),
    (
        "observatory", "staff", "noted", "clear", "visibility", "above", "the",
        "ridge", "after", "the", "evening", "fog", "lifted",
    ),
    (
        "the", "archivist", "folded", "the", "carbon", "copy", "neatly", "and",
        "placed", "it", "within", "the", "chronological", "binder",
    ),
    (
        "brass", "instruments", "were", "calibrated", "against", "the", "standard",
        "pendulum", "clock", "before", "dusk",
    ),
    (
        "minutes", "of", "the", "quarterly", "audit", "noted", "minor", "margin",
        "revisions", "in", "volume", "four",
    ),
    (
        "lantern", "oil", "levels", "and", "timber", "stores", "matched", "the",
        "previous", "season", "inventory", "without", "discrepancy",
    ),
    (
        "an", "unsigned", "memorandum", "requested", "fresh", "blotting", "paper",
        "for", "the", "reading", "desk",
    ),
    (
        "damp", "salt", "air", "drifted", "through", "the", "corridor", "whenever",
        "the", "courtyard", "transom", "remained", "ajar",
    ),
    (
        "caretakers", "swept", "the", "granite", "steps", "and", "checked", "the",
        "iron", "grating", "along", "the", "cellar", "wall",
    ),
    (
        "old", "survey", "charts", "lay", "flat", "beneath", "glass", "weights",
        "to", "prevent", "the", "edges", "from", "curling",
    ),
    (
        "the", "night", "custodian", "signed", "the", "boiler", "register", "and",
        "verified", "both", "corridor", "latches",
    ),
    (
        "spare", "pencils", "twine", "and", "gummed", "labels", "were", "stacked",
        "inside", "the", "utility", "cabinet",
    ),
    (
        "rainwater", "tapped", "softly", "against", "the", "skylight", "while", "the",
        "stenographer", "sorted", "outgoing", "parcels",
    ),
    (
        "wooden", "drawers", "swelled", "slightly", "in", "november", "requiring",
        "careful", "waxing", "along", "each", "runner",
    ),
    (
        "the", "registrar", "confirmed", "that", "every", "annex", "entry", "bore",
        "an", "audible", "stamp", "and", "page", "reference",
    ),
)

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("during", "the", "late", "autumn", "review"),
    ("after", "the", "morning", "mail", "arrived"),
    ("within", "the", "west", "archive", "annex"),
    ("before", "the", "evening", "bell", "settled"),
    ("under", "routine", "ledger", "inspection", "rules"),
)


def _validate_filler_pool() -> None:
    for group in (*_ARCHIVAL_CLAUSES, *_OPENING_SEEDS):
        for word in group:
            if not _ALPHA_WORD_RE.fullmatch(word):
                raise ValueError(f"Non-alphabetic filler word detected: {word!r}")


_validate_filler_pool()


def render_neutral_prose(
    slot_map: Mapping[int, str],
    *,
    rng: random.Random | None = None,
) -> str:
    """Weave exact codeword tokens from ``slot_map`` into neutral archival prose.

    Defaults ``rng`` to ``random.SystemRandom()`` while allowing an injected
    ``random.Random`` instance for deterministic unit tests.
    """
    if not slot_map:
        raise ValueError("slot_map must not be empty.")

    gen = random.SystemRandom() if rng is None else rng
    last_slot = max(slot_map)
    trailing_words = gen.randint(4, 8)
    total_words = last_slot + 1 + trailing_words

    stream: list[str] = list(gen.choice(_OPENING_SEEDS))
    while len(stream) < total_words:
        stream.extend(gen.choice(_ARCHIVAL_CLAUSES))
    words = stream[:total_words]

    # Overlay codewords verbatim at their required 0-based token indices.
    for pos, codeword in slot_map.items():
        words[pos] = codeword

    # Format into natural sentences and paragraphs without altering token counts.
    sentences: list[str] = []
    idx = 0
    while idx < len(words):
        remaining = len(words) - idx
        if remaining <= 22:
            chunk = words[idx:]
            idx = len(words)
        else:
            length = gen.randint(14, 21)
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
        p_len = gen.randint(4, 5)
        paragraphs.append(" ".join(sentences[p_idx : p_idx + p_len]))
        p_idx += p_len

    return "\n\n".join(paragraphs)

"""Neutral Sprint 1 archival prose generator (carrier_id = 0x00).

Every filler word is strictly alphabetic ASCII (``^[A-Za-z]+$``) with zero
contractions, zero apostrophes, zero hyphens, and zero abbreviations so filler
never shifts a codeword slot index.
"""

from __future__ import annotations

import random
import re
from collections.abc import Mapping

from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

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


D = DECOY_SLOT

NEUTRAL_GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=0x00,
    slug="neutral",
    openings=(
        BridgeTemplate(("within", "the", D, "sat", "this")),
        BridgeTemplate(("beside", "our", D, "lay", "that")),
        BridgeTemplate(("beneath", "each", D, "rested", "the")),
        BridgeTemplate(("near", "their", D, "stood", "one")),
        BridgeTemplate(("inside", "that", D, "remained", "our")),
        BridgeTemplate(("along", "this", D, "waited", "every")),
        BridgeTemplate(("above", "one", D, "hung", "their")),
        BridgeTemplate(("behind", "every", D, "settled", "the")),
        BridgeTemplate(("across", "the", D, "appeared", "this")),
        BridgeTemplate(("under", "our", D, "appeared", "each")),
        BridgeTemplate(("toward", "their", D, "settled", "that")),
        BridgeTemplate(("against", "the", D, "leaned", "one")),
    ),
    bridges={
        2: (
            BridgeTemplate(("beside", "the")),
            BridgeTemplate(("beneath", "this")),
            BridgeTemplate(("within", "that")),
            BridgeTemplate(("inside", "each")),
            BridgeTemplate(("near", "our")),
            BridgeTemplate(("above", "their")),
            BridgeTemplate(("behind", "one")),
            BridgeTemplate(("bearing", "every")),
            BridgeTemplate(("holding", "the")),
            BridgeTemplate(("marking", "this")),
            BridgeTemplate(("facing", "that")),
            BridgeTemplate(("beyond", "each")),
            BridgeTemplate(("under", "our")),
            BridgeTemplate(("across", "the")),
        ),
        3: (
            BridgeTemplate(("quietly", "beside", "the")),
            BridgeTemplate(("resting", "beneath", "this")),
            BridgeTemplate(("sealed", "within", "that")),
            BridgeTemplate(("folded", "inside", "each")),
            BridgeTemplate(("placed", "near", "our")),
            BridgeTemplate(("logged", "above", "their")),
            BridgeTemplate(("kept", "behind", "one")),
            BridgeTemplate(("stored", "under", "every")),
            BridgeTemplate(("softly", "facing", "the")),
            BridgeTemplate(("neatly", "marking", "this")),
            BridgeTemplate(("clerks", "inspected", "the"), starts_sentence=True),
            BridgeTemplate(("staff", "indexed", "this"), starts_sentence=True),
            BridgeTemplate(("records", "noted", "each"), starts_sentence=True),
            BridgeTemplate(("keepers", "examined", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", D, "held", "this"), starts_sentence=True),
            BridgeTemplate(("this", D, "matched", "our"), starts_sentence=True),
            BridgeTemplate(("that", D, "bore", "each"), starts_sentence=True),
            BridgeTemplate(("each", D, "marked", "the"), starts_sentence=True),
            BridgeTemplate(("one", D, "framed", "their"), starts_sentence=True),
            BridgeTemplate(("our", D, "kept", "every"), starts_sentence=True),
            BridgeTemplate(("their", D, "faced", "that"), starts_sentence=True),
            BridgeTemplate(("no", D, "obscured", "one"), starts_sentence=True),
            BridgeTemplate(("and", "clerks", "logged", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "staff", "checked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "keepers", "held", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "entries", "cited", "our"), comma_after_prev=True),
            BridgeTemplate(("neatly", "arranged", "beside", "that")),
            BridgeTemplate(("carefully", "filed", "within", "every")),
            BridgeTemplate(("plainly", "listed", "beneath", "one")),
            BridgeTemplate(("quietly", "cataloged", "near", "their")),
        ),
        5: (
            BridgeTemplate(("while", "the", D, "held", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "that", D, "marked", "each"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", D, "kept", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "each", D, "bore", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "their", D, "faced", "that"), comma_after_prev=True),
            BridgeTemplate(("once", "this", D, "matched", "our"), comma_after_prev=True),
            BridgeTemplate(("where", "one", D, "framed", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", D, "crossed", "the"), comma_after_prev=True),
            BridgeTemplate(("as", "the", D, "bordered", "their"), comma_after_prev=True),
            BridgeTemplate(("since", "no", D, "replaced", "this"), comma_after_prev=True),
            BridgeTemplate(("when", "our", D, "revealed", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", D, "shifted", "one"), comma_after_prev=True),
            BridgeTemplate(("beside", "the", D, "stood", "our"), starts_sentence=True),
            BridgeTemplate(("within", "this", D, "lay", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", D, "rested", "each"), starts_sentence=True),
            BridgeTemplate(("near", "each", D, "waited", "one"), starts_sentence=True),
            BridgeTemplate(("inside", "our", D, "sat", "their"), starts_sentence=True),
            BridgeTemplate(("behind", "their", D, "leaned", "every"), starts_sentence=True),
            BridgeTemplate(("along", "one", D, "appeared", "that"), starts_sentence=True),
            BridgeTemplate(("above", "every", D, "hung", "this"), starts_sentence=True),
            BridgeTemplate(("the", D, "quietly", "marked", "the"), starts_sentence=True),
            BridgeTemplate(("that", D, "plainly", "held", "our"), starts_sentence=True),
            BridgeTemplate(("this", D, "briefly", "framed", "each"), starts_sentence=True),
            BridgeTemplate(("each", D, "cleanly", "matched", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", D, "remained", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "each", D, "waited", "near", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", D, "rested", "within", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", D, "sat", "beneath", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", D, "stood", "inside", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", D, "leaned", "against", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", D, "lay", "under", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", D, "settled", "above", "each"), comma_after_prev=True),
            BridgeTemplate(("each", D, "awaited", "review", "near", "the"), starts_sentence=True),
            BridgeTemplate(("our", D, "bore", "tallies", "beside", "this"), starts_sentence=True),
            BridgeTemplate(("that", D, "held", "entries", "within", "that"), starts_sentence=True),
            BridgeTemplate(("this", D, "needed", "stamps", "beneath", "each"), starts_sentence=True),
            BridgeTemplate(("within", "that", D, "clerks", "filed", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", D, "staff", "logged", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "one", D, "keepers", "kept", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "their", D, "readers", "found", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "each", D, "notes", "cited", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("inside", "our", D, "records", "listed", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", D, "rested", "quietly", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", D, "remained", "sealed", "within", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", D, "waited", "patiently", "near", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", D, "lay", "flat", "beneath", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", D, "settled", "cleanly", "inside", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", D, "stood", "upright", "behind", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", D, "hung", "lightly", "above", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", D, "sat", "dry", "under", "each"), comma_after_prev=True),
            BridgeTemplate(("within", "our", D, "clerks", "quietly", "filed", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", D, "staff", "neatly", "logged", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "that", D, "keepers", "safely", "kept", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("inside", "each", D, "readers", "briefly", "noted", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "their", D, "officers", "duly", "placed", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "one", D, "hands", "calmly", "set", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "the", D, "watches", "clearly", "marked", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("under", "every", D, "teams", "plainly", "listed", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", D, "and", "each", D, "bordered", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", D, "with", "their", D, "flanked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", D, "and", "this", D, "framed", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", D, "beside", "every", D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", D, "near", "our", D, "covered", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", D, "under", "that", D, "marked", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", D, "above", "the", D, "shielded", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", D, "inside", "one", D, "guided", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", D, "settled", "our", D, "matched", "each"), starts_sentence=True),
            BridgeTemplate(("beside", "this", D, "and", "our", D, "stood", "the"), starts_sentence=True),
            BridgeTemplate(("within", "that", D, "and", "each", D, "lay", "this"), starts_sentence=True),
            BridgeTemplate(("beneath", "our", D, "near", "their", D, "rested", "that"), starts_sentence=True),
            BridgeTemplate(("inside", "one", D, "above", "every", D, "waited", "our"), starts_sentence=True),
            BridgeTemplate(("behind", "their", D, "below", "this", D, "leaned", "their"), starts_sentence=True),
            BridgeTemplate(("near", "every", D, "and", "one", D, "sat", "one"), starts_sentence=True),
            BridgeTemplate(("above", "the", D, "beyond", "that", D, "hung", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("inside", "our", "quiet", "chronological", "ledger")),
        ClosingTail(("beneath", "dry", "brass", "glass", "weights")),
        ClosingTail(("beside", "the", "north", "archive", "window")),
        ClosingTail(("without", "further", "archival", "notation", "overnight")),
        ClosingTail(("until", "the", "quiet", "morning", "check")),
        ClosingTail(("along", "each", "numbered", "gallery", "shelf")),
        ClosingTail(("clerks", "closed", "the", "chronological", "binder"), starts_sentence=True),
        ClosingTail(("the", D, "remained", "silent", "until", "dusk"), starts_sentence=True),
        ClosingTail(("our", D, "awaited", "morning", "inspection"), starts_sentence=True),
        ClosingTail(("no", D, "required", "further", "revision"), starts_sentence=True),
    ),
)

validate_grammar_spec(NEUTRAL_GRAMMAR_V2)


def render_neutral_prose_v2(
    slot_map: Mapping[int, str],
    *,
    rng: random.Random | None = None,
) -> str:
    """Render neutral archival prose (0x00) using the 0x21 bridge grammar."""
    return render_grammatical_prose(slot_map, NEUTRAL_GRAMMAR_V2, rng=rng)

"""Carrier 0x02 — Naturalist Field Log (observatory & expedition notebook)."""

from __future__ import annotations

import random
from collections.abc import Mapping

from sebald_carriers.base import (
    CarrierInfo,
    format_prose_paragraphs,
    frame_document,
    validate_word_pool,
    weave_tokens,
)
from sebald_core.crypto import CARRIER_FIELD_LOG, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("at", "first", "light", "above", "the"),
    ("along", "the", "damp", "tidal", "shelf"),
    ("during", "the", "steady", "morning", "squall"),
    ("beneath", "low", "slate", "cloud", "cover"),
    ("near", "the", "northern", "stone", "marker"),
)

_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "the", "brass", "barometer", "registered", "a", "gradual", "decline",
        "while", "salt", "mist", "crossed", "the", "outer", "breakwater",
    ),
    (
        "two", "gray", "herons", "held", "their", "stance", "among", "the",
        "reeds", "until", "the", "harbor", "ferry", "passed",
    ),
    (
        "lichen", "colonies", "along", "the", "basalt", "wall", "remained",
        "damp", "and", "unusually", "pale", "after", "midnight", "rain",
    ),
    (
        "wind", "shifted", "quietly", "toward", "the", "northwest", "carrying",
        "pine", "resin", "from", "the", "upper", "ridge",
    ),
    (
        "fresh", "soil", "samples", "were", "sealed", "inside", "numbered",
        "glass", "jars", "and", "labeled", "in", "waterproof", "ink",
    ),
    (
        "tide", "pools", "near", "the", "granite", "jetty", "contained",
        "small", "amber", "kelp", "fronds", "and", "smooth", "pebbles",
    ),
    (
        "visibility", "across", "the", "estuary", "improved", "briefly",
        "before", "evening", "fog", "reclaimed", "the", "lighthouse", "point",
    ),
    (
        "observers", "sketched", "fern", "venation", "using", "dry", "graphite",
        "to", "avoid", "smearing", "the", "linen", "pages",
    ),
    (
        "a", "solitary", "curlew", "called", "twice", "from", "the", "mudflats",
        "then", "disappeared", "beyond", "the", "timber", "pilings",
    ),
    (
        "frost", "gathered", "thinly", "upon", "the", "brass", "rain", "gauge",
        "well", "before", "dawn", "broke", "over", "the", "bay",
    ),
    (
        "dried", "seed", "pods", "were", "pressed", "between", "sheets", "of",
        "unbleached", "blotting", "paper", "inside", "cedar", "boards",
    ),
    (
        "the", "compass", "needle", "settled", "cleanly", "once", "moved",
        "away", "from", "the", "iron", "lantern", "frame",
    ),
    (
        "surface", "water", "felt", "noticeably", "colder", "beside", "the",
        "shaded", "culvert", "than", "near", "the", "open", "channel",
    ),
    (
        "field", "sketches", "and", "bearing", "tables", "were", "transcribed",
        "into", "the", "permanent", "observatory", "journal", "at", "dusk",
    ),
)

validate_word_pool(_OPENING_SEEDS, _CLAUSES)

_D = DECOY_SLOT

GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=CARRIER_FIELD_LOG,
    slug="field-log",
    openings=(
        BridgeTemplate(("along", "the", _D, "lay", "this")),
        BridgeTemplate(("beneath", "our", _D, "rested", "that")),
        BridgeTemplate(("near", "each", _D, "stood", "the")),
        BridgeTemplate(("across", "their", _D, "settled", "one")),
        BridgeTemplate(("above", "that", _D, "hung", "our")),
        BridgeTemplate(("beside", "this", _D, "waited", "every")),
        BridgeTemplate(("below", "one", _D, "settled", "their")),
        BridgeTemplate(("behind", "every", _D, "rested", "the")),
        BridgeTemplate(("within", "the", _D, "gleamed", "this")),
        BridgeTemplate(("around", "our", _D, "lingered", "each")),
        BridgeTemplate(("toward", "their", _D, "appeared", "that")),
        BridgeTemplate(("beyond", "the", _D, "stood", "one")),
    ),
    bridges={
        2: (
            BridgeTemplate(("along", "the")),
            BridgeTemplate(("beneath", "this")),
            BridgeTemplate(("across", "that")),
            BridgeTemplate(("beside", "each")),
            BridgeTemplate(("near", "our")),
            BridgeTemplate(("above", "their")),
            BridgeTemplate(("below", "one")),
            BridgeTemplate(("behind", "every")),
            BridgeTemplate(("facing", "the")),
            BridgeTemplate(("overlooking", "this")),
            BridgeTemplate(("bordering", "that")),
            BridgeTemplate(("sheltering", "each")),
            BridgeTemplate(("shading", "our")),
            BridgeTemplate(("around", "their")),
        ),
        3: (
            BridgeTemplate(("damply", "beside", "the")),
            BridgeTemplate(("quietly", "along", "this")),
            BridgeTemplate(("resting", "beneath", "that")),
            BridgeTemplate(("sheltered", "below", "each")),
            BridgeTemplate(("perched", "above", "our")),
            BridgeTemplate(("anchored", "near", "their")),
            BridgeTemplate(("drifting", "across", "one")),
            BridgeTemplate(("gathered", "behind", "every")),
            BridgeTemplate(("lowly", "facing", "the")),
            BridgeTemplate(("clearly", "bordering", "this")),
            BridgeTemplate(("observers", "sketched", "the"), starts_sentence=True),
            BridgeTemplate(("watchers", "sighted", "this"), starts_sentence=True),
            BridgeTemplate(("keepers", "measured", "each"), starts_sentence=True),
            BridgeTemplate(("surveys", "recorded", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", _D, "sheltered", "this"), starts_sentence=True),
            BridgeTemplate(("this", _D, "bordered", "our"), starts_sentence=True),
            BridgeTemplate(("that", _D, "shaded", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "faced", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "flanked", "their"), starts_sentence=True),
            BridgeTemplate(("their", _D, "marked", "every"), starts_sentence=True),
            BridgeTemplate(("one", _D, "crossed", "that"), starts_sentence=True),
            BridgeTemplate(("no", _D, "hid", "one"), starts_sentence=True),
            BridgeTemplate(("and", "observers", "noted", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "watchers", "tracked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "keepers", "logged", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "gusts", "brushed", "our"), comma_after_prev=True),
            BridgeTemplate(("partially", "hidden", "beneath", "that")),
            BridgeTemplate(("thinly", "frosted", "along", "every")),
            BridgeTemplate(("quietly", "anchored", "near", "one")),
            BridgeTemplate(("clearly", "visible", "across", "their")),
        ),
        5: (
            BridgeTemplate(("while", "the", _D, "shaded", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "that", _D, "bordered", "each"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "sheltered", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "each", _D, "faced", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "their", _D, "crossed", "that"), comma_after_prev=True),
            BridgeTemplate(("once", "this", _D, "cleared", "our"), comma_after_prev=True),
            BridgeTemplate(("where", "one", _D, "flanked", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", _D, "masked", "the"), comma_after_prev=True),
            BridgeTemplate(("as", "the", _D, "mirrored", "their"), comma_after_prev=True),
            BridgeTemplate(("since", "no", _D, "blocked", "this"), comma_after_prev=True),
            BridgeTemplate(("when", "our", _D, "revealed", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", _D, "obscured", "one"), comma_after_prev=True),
            BridgeTemplate(("beneath", "the", _D, "rested", "our"), starts_sentence=True),
            BridgeTemplate(("along", "this", _D, "lay", "the"), starts_sentence=True),
            BridgeTemplate(("near", "that", _D, "stood", "each"), starts_sentence=True),
            BridgeTemplate(("above", "each", _D, "hung", "one"), starts_sentence=True),
            BridgeTemplate(("beside", "our", _D, "waited", "their"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "rested", "every"), starts_sentence=True),
            BridgeTemplate(("across", "one", _D, "gleamed", "that"), starts_sentence=True),
            BridgeTemplate(("around", "every", _D, "lingered", "this"), starts_sentence=True),
            BridgeTemplate(("the", _D, "faintly", "marked", "the"), starts_sentence=True),
            BridgeTemplate(("that", _D, "quietly", "shaded", "our"), starts_sentence=True),
            BridgeTemplate(("this", _D, "briefly", "framed", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "clearly", "cleared", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", _D, "lingered", "along", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "each", _D, "waited", "near", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "rested", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "hovered", "above", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "settled", "below", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "stood", "beside", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "drifted", "across", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "gathered", "behind", "each"), comma_after_prev=True),
            BridgeTemplate(("each", _D, "showed", "moisture", "near", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "caught", "drizzle", "along", "this"), starts_sentence=True),
            BridgeTemplate(("that", _D, "held", "pebbles", "beneath", "that"), starts_sentence=True),
            BridgeTemplate(("this", _D, "trapped", "frost", "above", "each"), starts_sentence=True),
            BridgeTemplate(("along", "that", _D, "observers", "found", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "this", _D, "watchers", "logged", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "one", _D, "keepers", "sighted", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "their", _D, "sketches", "noted", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "each", _D, "readings", "placed", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("across", "our", _D, "entries", "tracked", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", _D, "drifted", "slowly", "along", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", _D, "rested", "quietly", "beneath", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "waited", "motionless", "near", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "hovered", "briefly", "above", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "settled", "softly", "below", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "stood", "damp", "beside", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "shone", "pale", "across", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "cooled", "thinly", "behind", "each"), comma_after_prev=True),
            BridgeTemplate(("along", "our", _D, "observers", "quietly", "noted", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "this", _D, "watchers", "briefly", "logged", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "that", _D, "keepers", "safely", "mapped", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "each", _D, "surveys", "clearly", "marked", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "their", _D, "entries", "calmly", "cited", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "one", _D, "sketches", "neatly", "placed", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("across", "the", _D, "readers", "slowly", "tracked", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("around", "every", _D, "records", "plainly", "listed", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", _D, "and", "each", _D, "bordered", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", _D, "with", "their", _D, "flanked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "and", "this", _D, "shaded", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", _D, "beside", "every", _D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", _D, "near", "our", _D, "sheltered", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", _D, "under", "that", _D, "marked", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", _D, "above", "the", _D, "shielded", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "along", "one", _D, "framed", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", _D, "cleared", "our", _D, "bordered", "each"), starts_sentence=True),
            BridgeTemplate(("along", "this", _D, "and", "our", _D, "lay", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", _D, "and", "each", _D, "rested", "this"), starts_sentence=True),
            BridgeTemplate(("near", "our", _D, "beside", "their", _D, "stood", "that"), starts_sentence=True),
            BridgeTemplate(("above", "one", _D, "beyond", "every", _D, "hung", "our"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "below", "this", _D, "rested", "their"), starts_sentence=True),
            BridgeTemplate(("across", "every", _D, "and", "one", _D, "gleamed", "one"), starts_sentence=True),
            BridgeTemplate(("around", "the", _D, "near", "that", _D, "lingered", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("before", "evening", "coastal", "fog", "returned")),
        ClosingTail(("above", "the", "outer", "granite", "breakwater")),
        ClosingTail(("across", "the", "estuary", "before", "dawn")),
        ClosingTail(("beneath", "low", "slate", "cloud", "cover")),
        ClosingTail(("during", "the", "quiet", "midnight", "squall")),
        ClosingTail(("beyond", "the", "northern", "jetty", "marker")),
        ClosingTail(("observers", "closed", "the", "observatory", "journal"), starts_sentence=True),
        ClosingTail(("our", _D, "remained", "cold", "until", "dusk"), starts_sentence=True),
        ClosingTail(("that", _D, "awaited", "dry", "sunlight"), starts_sentence=True),
        ClosingTail(("no", _D, "showed", "further", "drift"), starts_sentence=True),
    ),
)

validate_grammar_spec(GRAMMAR_V2)

_HEADER_LINES: tuple[str, ...] = (
    "V.F.D. // NATURALIST FIELD LOG",
    "STATION: North Ridge Observatory",
    "CONDITIONS: Barometer steady, low coastal cloud",
)

_FOOTER_LINES: tuple[str, ...] = (
    "Recorded in duplicate; brass hygrometer recalibrated before dusk.",
)


class FieldLogCarrier:
    """Observatory and expedition naturalist field notebook carrier (``0x02``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_FIELD_LOG,
        slug="field-log",
        name="Naturalist Field Log",
        description="Dated observatory and expedition notebook with weather and botanical notes.",
        aesthetic_tags=("observatory", "naturalist", "field-notes"),
    )

    def render(
        self,
        slot_map: Mapping[int, str],
        *,
        cover_text: str | None = None,
        rng: random.Random | None = None,
        version: int = PROTOCOL_VERSION_V2,
    ) -> str:
        del cover_text
        gen = random.SystemRandom() if rng is None else rng
        if version == PROTOCOL_VERSION_V1:
            words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
            body = format_prose_paragraphs(words, rng=gen)
        else:
            body = render_grammatical_prose(slot_map, GRAMMAR_V2, rng=gen)
        entry_num = f"ENTRY {gen.randint(100, 999)}.{gen.randint(1, 9)}"
        header = (
            _HEADER_LINES[0],
            entry_num,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

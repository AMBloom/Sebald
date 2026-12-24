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
from sebald_core.crypto import CARRIER_FIELD_LOG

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
    ) -> str:
        gen = random.SystemRandom() if rng is None else rng
        words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
        body = format_prose_paragraphs(words, rng=gen)
        entry_num = f"ENTRY {gen.randint(100, 999)}.{gen.randint(1, 9)}"
        header = (
            _HEADER_LINES[0],
            entry_num,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

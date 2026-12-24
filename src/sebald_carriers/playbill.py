"""Carrier 0x03 — Theatrical Playbill / Critique (dry municipal arts column)."""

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
from sebald_core.crypto import CARRIER_PLAYBILL

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("although", "the", "printed", "programme", "promised"),
    ("curtain", "rose", "precisely", "six", "minutes"),
    ("from", "the", "rear", "balcony", "seating"),
    ("during", "the", "long", "second", "intermission"),
    ("municipal", "audiences", "assembled", "with", "quiet"),
)

_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "the", "stage", "manager", "adjusted", "the", "amber", "footlights",
        "while", "patrons", "folded", "their", "creased", "playbills",
    ),
    (
        "acoustic", "damping", "along", "the", "velvet", "boxes", "softened",
        "every", "aside", "spoken", "near", "the", "proscenium", "arch",
    ),
    (
        "a", "lone", "cellist", "maintained", "admirable", "restraint",
        "throughout", "an", "otherwise", "ambitious", "overture",
    ),
    (
        "painted", "canvas", "backdrops", "depicted", "an", "autumn", "harbor",
        "with", "more", "thrift", "than", "persuasion",
    ),
    (
        "the", "principal", "performer", "delivered", "each", "line", "with",
        "measured", "gravity", "and", "almost", "no", "visible", "hurry",
    ),
    (
        "ushers", "reminded", "late", "arrivals", "to", "wait", "beside",
        "the", "marble", "lobby", "until", "the", "scene", "change",
    ),
    (
        "wardrobe", "staff", "favored", "wool", "coats", "and", "muted",
        "charcoal", "hats", "suitable", "for", "an", "overcast", "matinee",
    ),
    (
        "applause", "remained", "polite", "yet", "brief", "suggesting", "the",
        "evening", "review", "would", "adopt", "a", "measured", "tone",
    ),
    (
        "brass", "chimes", "sounded", "thrice", "inside", "the", "foyer",
        "before", "the", "heavy", "crimson", "curtain", "parted", "again",
    ),
    (
        "the", "lighting", "plot", "relied", "heavily", "upon", "cool",
        "slate", "lanterns", "suspended", "behind", "gauze", "scrims",
    ),
    (
        "critics", "in", "row", "four", "compared", "penciled", "notes",
        "while", "stagehands", "rolled", "timber", "pillars", "offstage",
    ),
    (
        "no", "encore", "was", "offered", "and", "the", "cloakroom", "queue",
        "dispersed", "into", "damp", "evening", "drizzle",
    ),
    (
        "the", "printed", "errata", "insert", "corrected", "two", "misspelled",
        "surnames", "among", "the", "ensemble", "credits",
    ),
    (
        "despite", "a", "minor", "prop", "delay", "during", "act", "three",
        "the", "company", "concluded", "with", "tidy", "precision",
    ),
)

validate_word_pool(_OPENING_SEEDS, _CLAUSES)

_HEADER_LINES: tuple[str, ...] = (
    "V.F.D. // OPENING NIGHT NOTICE",
    "HOUSE: Municipal Lyceum",
    "PROGRAMME: Matinee & Evening Performance",
)

_FOOTER_LINES: tuple[str, ...] = (
    "Intermission chimes sound thrice; late arrivals seated in the rear gallery.",
)


class PlaybillCarrier:
    """Dry, understated theatrical playbill and critique carrier (``0x03``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_PLAYBILL,
        slug="playbill",
        name="Theatrical Playbill / Critique",
        description="Opening-night programme notice and dry, unimpressed arts column.",
        aesthetic_tags=("theatrical", "critique", "playbill"),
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
        seat_note = f"EDITION: Gallery Notice No. {gen.randint(12, 98)}"
        header = (
            _HEADER_LINES[0],
            seat_note,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

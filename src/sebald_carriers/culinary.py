"""Carrier 0x04 — Culinary Notice / Recipe Card (formal household instruction sheet)."""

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
from sebald_core.crypto import CARRIER_CULINARY

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("before", "lighting", "the", "iron", "range"),
    ("inspect", "every", "pantry", "tin", "carefully"),
    ("using", "clean", "linen", "towels", "dry"),
    ("measure", "the", "cellar", "stock", "beforehand"),
    ("place", "the", "heavy", "skillet", "quietly"),
)

_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "warm", "the", "stoneware", "platter", "beside", "the", "oven",
        "door", "while", "the", "clear", "broth", "simmers", "gently",
    ),
    (
        "bruise", "fresh", "rosemary", "sprigs", "with", "the", "flat",
        "blade", "and", "steep", "them", "inside", "covered", "earthenware",
    ),
    (
        "coarse", "gray", "salt", "and", "whole", "peppercorns", "should",
        "be", "ground", "only", "moments", "prior", "to", "service",
    ),
    (
        "skim", "the", "copper", "saucepan", "patiently", "with", "a",
        "slotted", "spoon", "until", "the", "surface", "turns", "glossy",
    ),
    (
        "store", "unbleached", "flour", "and", "dried", "bay", "leaves",
        "away", "from", "direct", "window", "light", "and", "damp",
    ),
    (
        "allow", "the", "shallots", "to", "soften", "slowly", "in", "pale",
        "butter", "without", "browning", "along", "the", "outer", "edges",
    ),
    (
        "cool", "the", "tart", "crust", "upon", "a", "wire", "rack",
        "before", "brushing", "the", "rim", "with", "beaten", "egg",
    ),
    (
        "the", "household", "steward", "prefers", "plain", "parsley", "and",
        "lemon", "zest", "over", "heavier", "winter", "garnishes",
    ),
    (
        "label", "every", "preserved", "jar", "in", "neat", "ink",
        "recording", "both", "orchard", "lot", "and", "cellar", "shelf",
    ),
    (
        "fold", "the", "whipped", "cream", "deliberately", "until", "no",
        "streak", "remains", "inside", "the", "ceramic", "mixing", "bowl",
    ),
    (
        "do", "not", "crowd", "the", "roasting", "pan", "lest", "steam",
        "spoil", "the", "crispness", "of", "the", "root", "vegetables",
    ),
    (
        "serve", "the", "broth", "in", "preheated", "bowls", "accompanied",
        "by", "thin", "slices", "of", "toasted", "rye", "bread",
    ),
    (
        "wipe", "down", "the", "walnut", "chopping", "board", "with",
        "warm", "vinegar", "and", "store", "it", "upright", "overnight",
    ),
    (
        "return", "this", "instruction", "card", "to", "the", "enamel",
        "tin", "box", "upon", "completing", "the", "evening", "service",
    ),
)

validate_word_pool(_OPENING_SEEDS, _CLAUSES)

_HEADER_LINES: tuple[str, ...] = (
    "V.F.D. // PANTRY & CULINARY NOTICE",
    "CARD: Household Provisioning Sheet",
    "STORAGE: Cool stone cellar, upper rack",
)

_FOOTER_LINES: tuple[str, ...] = (
    "Serve promptly on warmed stoneware; retain card inside tin box.",
)


class CulinaryCarrier:
    """Formally understated culinary notice and recipe card carrier (``0x04``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_CULINARY,
        slug="culinary",
        name="Culinary Notice / Recipe Card",
        description="Oddly formal household provisioning sheet and pantry instruction card.",
        aesthetic_tags=("culinary", "pantry", "recipe-card"),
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
        card_ref = f"CARD NO.: P-{gen.randint(10, 99)}/{gen.randint(100, 999)}"
        header = (
            _HEADER_LINES[0],
            card_ref,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

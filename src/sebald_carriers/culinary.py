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
from sebald_core.crypto import CARRIER_CULINARY, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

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

_D = DECOY_SLOT

GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=CARRIER_CULINARY,
    slug="culinary",
    openings=(
        BridgeTemplate(("beside", "the", _D, "waited", "this")),
        BridgeTemplate(("beneath", "our", _D, "rested", "that")),
        BridgeTemplate(("inside", "each", _D, "rested", "the")),
        BridgeTemplate(("near", "their", _D, "stood", "one")),
        BridgeTemplate(("behind", "that", _D, "sat", "our")),
        BridgeTemplate(("above", "this", _D, "hung", "every")),
        BridgeTemplate(("around", "one", _D, "settled", "their")),
        BridgeTemplate(("within", "every", _D, "remained", "the")),
        BridgeTemplate(("against", "the", _D, "leaned", "this")),
        BridgeTemplate(("below", "our", _D, "lay", "each")),
        BridgeTemplate(("along", "their", _D, "waited", "that")),
        BridgeTemplate(("beyond", "the", _D, "rested", "one")),
    ),
    bridges={
        2: (
            BridgeTemplate(("beside", "the")),
            BridgeTemplate(("inside", "this")),
            BridgeTemplate(("beneath", "that")),
            BridgeTemplate(("within", "each")),
            BridgeTemplate(("near", "our")),
            BridgeTemplate(("above", "their")),
            BridgeTemplate(("behind", "one")),
            BridgeTemplate(("holding", "every")),
            BridgeTemplate(("warming", "the")),
            BridgeTemplate(("cooling", "this")),
            BridgeTemplate(("covering", "that")),
            BridgeTemplate(("lining", "each")),
            BridgeTemplate(("around", "our")),
            BridgeTemplate(("below", "their")),
        ),
        3: (
            BridgeTemplate(("gently", "beside", "the")),
            BridgeTemplate(("slowly", "inside", "this")),
            BridgeTemplate(("cooled", "beneath", "that")),
            BridgeTemplate(("stored", "within", "each")),
            BridgeTemplate(("placed", "near", "our")),
            BridgeTemplate(("warmed", "above", "their")),
            BridgeTemplate(("tucked", "behind", "one")),
            BridgeTemplate(("resting", "below", "every")),
            BridgeTemplate(("neatly", "covering", "the")),
            BridgeTemplate(("lightly", "lining", "this")),
            BridgeTemplate(("stewards", "washed", "the"), starts_sentence=True),
            BridgeTemplate(("cooks", "prepared", "this"), starts_sentence=True),
            BridgeTemplate(("helpers", "rinsed", "each"), starts_sentence=True),
            BridgeTemplate(("keepers", "stored", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", _D, "warmed", "this"), starts_sentence=True),
            BridgeTemplate(("this", _D, "cooled", "our"), starts_sentence=True),
            BridgeTemplate(("that", _D, "covered", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "lined", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "held", "their"), starts_sentence=True),
            BridgeTemplate(("their", _D, "matched", "every"), starts_sentence=True),
            BridgeTemplate(("one", _D, "sheltered", "that"), starts_sentence=True),
            BridgeTemplate(("no", _D, "spoiled", "one"), starts_sentence=True),
            BridgeTemplate(("and", "stewards", "checked", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "cooks", "warmed", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "helpers", "wiped", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "keepers", "kept", "our"), comma_after_prev=True),
            BridgeTemplate(("neatly", "rinsed", "beside", "that")),
            BridgeTemplate(("carefully", "stored", "inside", "every")),
            BridgeTemplate(("dryly", "wrapped", "beneath", "one")),
            BridgeTemplate(("lightly", "dusted", "near", "their")),
        ),
        5: (
            BridgeTemplate(("while", "the", _D, "warmed", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "that", _D, "covered", "each"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "cooled", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "each", _D, "lined", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "their", _D, "held", "that"), comma_after_prev=True),
            BridgeTemplate(("once", "this", _D, "dried", "our"), comma_after_prev=True),
            BridgeTemplate(("where", "one", _D, "steeped", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", _D, "chilled", "the"), comma_after_prev=True),
            BridgeTemplate(("as", "the", _D, "simmered", "their"), comma_after_prev=True),
            BridgeTemplate(("since", "no", _D, "crowded", "this"), comma_after_prev=True),
            BridgeTemplate(("when", "our", _D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", _D, "tainted", "one"), comma_after_prev=True),
            BridgeTemplate(("beside", "the", _D, "stood", "our"), starts_sentence=True),
            BridgeTemplate(("inside", "this", _D, "rested", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", _D, "rested", "each"), starts_sentence=True),
            BridgeTemplate(("within", "each", _D, "waited", "one"), starts_sentence=True),
            BridgeTemplate(("near", "our", _D, "sat", "their"), starts_sentence=True),
            BridgeTemplate(("above", "their", _D, "hung", "every"), starts_sentence=True),
            BridgeTemplate(("behind", "one", _D, "lay", "that"), starts_sentence=True),
            BridgeTemplate(("below", "every", _D, "settled", "this"), starts_sentence=True),
            BridgeTemplate(("the", _D, "gently", "warmed", "the"), starts_sentence=True),
            BridgeTemplate(("that", _D, "slowly", "cooled", "our"), starts_sentence=True),
            BridgeTemplate(("this", _D, "cleanly", "lined", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "neatly", "matched", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", _D, "cooled", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "each", _D, "waited", "inside", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "rested", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "stayed", "within", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "sat", "near", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "hung", "above", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "lay", "behind", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "settled", "below", "each"), comma_after_prev=True),
            BridgeTemplate(("each", _D, "awaited", "rinsing", "beside", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "held", "parsley", "inside", "this"), starts_sentence=True),
            BridgeTemplate(("that", _D, "kept", "spices", "beneath", "that"), starts_sentence=True),
            BridgeTemplate(("this", _D, "needed", "drying", "near", "each"), starts_sentence=True),
            BridgeTemplate(("inside", "that", _D, "stewards", "stored", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "cooks", "placed", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "one", _D, "helpers", "wiped", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "their", _D, "keepers", "checked", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "notes", "listed", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "our", _D, "labels", "marked", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", _D, "cooled", "slowly", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", _D, "rested", "dry", "inside", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "stayed", "covered", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "waited", "cleanly", "within", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "settled", "neatly", "near", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "hung", "upright", "above", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "lay", "flat", "behind", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "dried", "fully", "below", "each"), comma_after_prev=True),
            BridgeTemplate(("inside", "our", _D, "stewards", "neatly", "stored", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "cooks", "gently", "placed", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "that", _D, "helpers", "safely", "kept", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "keepers", "dryly", "wrapped", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "their", _D, "notes", "clearly", "marked", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "one", _D, "labels", "plainly", "cited", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("below", "the", _D, "boards", "quietly", "held", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "every", _D, "racks", "calmly", "held", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", _D, "and", "each", _D, "lined", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", _D, "with", "their", _D, "covered", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "and", "this", _D, "framed", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", _D, "beside", "every", _D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", _D, "near", "our", _D, "warmed", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", _D, "under", "that", _D, "cooled", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", _D, "above", "the", _D, "shielded", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "inside", "one", _D, "steeped", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", _D, "cooled", "our", _D, "lined", "each"), starts_sentence=True),
            BridgeTemplate(("beside", "this", _D, "and", "our", _D, "stood", "the"), starts_sentence=True),
            BridgeTemplate(("inside", "that", _D, "and", "each", _D, "lay", "this"), starts_sentence=True),
            BridgeTemplate(("beneath", "our", _D, "near", "their", _D, "rested", "that"), starts_sentence=True),
            BridgeTemplate(("within", "one", _D, "above", "every", _D, "waited", "our"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "below", "this", _D, "rested", "their"), starts_sentence=True),
            BridgeTemplate(("near", "every", _D, "and", "one", _D, "sat", "one"), starts_sentence=True),
            BridgeTemplate(("above", "the", _D, "around", "that", _D, "hung", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("inside", "the", "cool", "stone", "cellar")),
        ClosingTail(("upon", "the", "upper", "wire", "rack")),
        ClosingTail(("beside", "the", "warm", "iron", "range")),
        ClosingTail(("away", "from", "direct", "window", "light")),
        ClosingTail(("along", "the", "clean", "pantry", "shelf")),
        ClosingTail(("until", "the", "next", "evening", "service")),
        ClosingTail(("stewards", "wiped", "every", "pantry", "container"), starts_sentence=True),
        ClosingTail(("our", _D, "cooled", "slowly", "overnight"), starts_sentence=True),
        ClosingTail(("that", _D, "awaited", "morning", "service"), starts_sentence=True),
        ClosingTail(("no", _D, "required", "extra", "seasoning"), starts_sentence=True),
    ),
)

validate_grammar_spec(GRAMMAR_V2)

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
        version: int = PROTOCOL_VERSION_V2,
    ) -> str:
        del cover_text
        gen = random.SystemRandom() if rng is None else rng
        if version == PROTOCOL_VERSION_V1:
            words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
            body = format_prose_paragraphs(words, rng=gen)
        else:
            body = render_grammatical_prose(slot_map, GRAMMAR_V2, rng=gen)
        card_ref = f"CARD NO.: P-{gen.randint(10, 99)}/{gen.randint(100, 999)}"
        header = (
            _HEADER_LINES[0],
            card_ref,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

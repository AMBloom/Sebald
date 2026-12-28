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
from sebald_core.crypto import CARRIER_PLAYBILL, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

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

_D = DECOY_SLOT

GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=CARRIER_PLAYBILL,
    slug="playbill",
    openings=(
        BridgeTemplate(("behind", "the", _D, "waited", "this")),
        BridgeTemplate(("beside", "our", _D, "stood", "that")),
        BridgeTemplate(("beneath", "each", _D, "rested", "the")),
        BridgeTemplate(("above", "their", _D, "hung", "one")),
        BridgeTemplate(("near", "that", _D, "appeared", "our")),
        BridgeTemplate(("inside", "this", _D, "gleamed", "every")),
        BridgeTemplate(("beyond", "one", _D, "waited", "their")),
        BridgeTemplate(("along", "every", _D, "leaned", "the")),
        BridgeTemplate(("before", "the", _D, "lay", "this")),
        BridgeTemplate(("around", "our", _D, "sat", "each")),
        BridgeTemplate(("within", "their", _D, "remained", "that")),
        BridgeTemplate(("against", "the", _D, "settled", "one")),
    ),
    bridges={
        2: (
            BridgeTemplate(("beside", "the")),
            BridgeTemplate(("behind", "this")),
            BridgeTemplate(("beneath", "that")),
            BridgeTemplate(("above", "each")),
            BridgeTemplate(("within", "our")),
            BridgeTemplate(("near", "their")),
            BridgeTemplate(("beyond", "one")),
            BridgeTemplate(("framing", "every")),
            BridgeTemplate(("lighting", "the")),
            BridgeTemplate(("echoing", "this")),
            BridgeTemplate(("facing", "that")),
            BridgeTemplate(("shading", "each")),
            BridgeTemplate(("around", "our")),
            BridgeTemplate(("before", "their")),
        ),
        3: (
            BridgeTemplate(("dimly", "beside", "the")),
            BridgeTemplate(("quietly", "behind", "this")),
            BridgeTemplate(("placed", "beneath", "that")),
            BridgeTemplate(("hung", "above", "each")),
            BridgeTemplate(("seated", "near", "our")),
            BridgeTemplate(("framed", "within", "their")),
            BridgeTemplate(("staged", "beyond", "one")),
            BridgeTemplate(("rested", "before", "every")),
            BridgeTemplate(("softly", "lighting", "the")),
            BridgeTemplate(("neatly", "framing", "this")),
            BridgeTemplate(("ushers", "pointed", "the"), starts_sentence=True),
            BridgeTemplate(("patrons", "studied", "this"), starts_sentence=True),
            BridgeTemplate(("critics", "noted", "each"), starts_sentence=True),
            BridgeTemplate(("actors", "faced", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", _D, "framed", "this"), starts_sentence=True),
            BridgeTemplate(("this", _D, "echoed", "our"), starts_sentence=True),
            BridgeTemplate(("that", _D, "steered", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "matched", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "shaded", "their"), starts_sentence=True),
            BridgeTemplate(("their", _D, "flanked", "every"), starts_sentence=True),
            BridgeTemplate(("one", _D, "marked", "that"), starts_sentence=True),
            BridgeTemplate(("no", _D, "spoiled", "one"), starts_sentence=True),
            BridgeTemplate(("and", "patrons", "viewed", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "critics", "noted", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "ushers", "held", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "actors", "eyed", "our"), comma_after_prev=True),
            BridgeTemplate(("softly", "lit", "beneath", "that")),
            BridgeTemplate(("briefly", "seen", "behind", "every")),
            BridgeTemplate(("calmly", "placed", "near", "one")),
            BridgeTemplate(("neatly", "staged", "within", "their")),
        ),
        5: (
            BridgeTemplate(("while", "the", _D, "framed", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "that", _D, "echoed", "each"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "shaded", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "each", _D, "matched", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "their", _D, "flanked", "that"), comma_after_prev=True),
            BridgeTemplate(("once", "this", _D, "marked", "our"), comma_after_prev=True),
            BridgeTemplate(("where", "one", _D, "greeted", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", _D, "dimmed", "the"), comma_after_prev=True),
            BridgeTemplate(("as", "the", _D, "outlined", "their"), comma_after_prev=True),
            BridgeTemplate(("since", "no", _D, "upstaged", "this"), comma_after_prev=True),
            BridgeTemplate(("when", "our", _D, "revealed", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", _D, "replaced", "one"), comma_after_prev=True),
            BridgeTemplate(("behind", "the", _D, "stood", "our"), starts_sentence=True),
            BridgeTemplate(("beside", "this", _D, "lay", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", _D, "rested", "each"), starts_sentence=True),
            BridgeTemplate(("above", "each", _D, "hung", "one"), starts_sentence=True),
            BridgeTemplate(("near", "our", _D, "waited", "their"), starts_sentence=True),
            BridgeTemplate(("within", "their", _D, "gleamed", "every"), starts_sentence=True),
            BridgeTemplate(("beyond", "one", _D, "appeared", "that"), starts_sentence=True),
            BridgeTemplate(("before", "every", _D, "sat", "this"), starts_sentence=True),
            BridgeTemplate(("the", _D, "quietly", "framed", "the"), starts_sentence=True),
            BridgeTemplate(("that", _D, "softly", "echoed", "our"), starts_sentence=True),
            BridgeTemplate(("this", _D, "plainly", "matched", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "briefly", "shaded", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", _D, "waited", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "each", _D, "rested", "behind", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "gleamed", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "hung", "above", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "stood", "within", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "sat", "near", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "leaned", "beyond", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "paused", "before", "each"), comma_after_prev=True),
            BridgeTemplate(("each", _D, "drew", "murmurs", "beside", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "kept", "restraint", "behind", "this"), starts_sentence=True),
            BridgeTemplate(("that", _D, "lacked", "urgency", "beneath", "that"), starts_sentence=True),
            BridgeTemplate(("this", _D, "earned", "applause", "near", "each"), starts_sentence=True),
            BridgeTemplate(("behind", "that", _D, "patrons", "studied", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "critics", "noted", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "one", _D, "ushers", "pointed", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "their", _D, "actors", "eyed", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "players", "held", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "our", _D, "viewers", "found", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", _D, "waited", "dimly", "beside", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", _D, "remained", "quiet", "behind", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "rested", "calmly", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "hung", "still", "above", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "paused", "briefly", "within", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "stood", "ready", "near", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "shone", "softly", "beyond", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "settled", "neatly", "before", "each"), comma_after_prev=True),
            BridgeTemplate(("behind", "our", _D, "patrons", "quietly", "viewed", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "critics", "briefly", "noted", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "that", _D, "ushers", "calmly", "held", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "actors", "neatly", "placed", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "their", _D, "players", "softly", "framed", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "one", _D, "viewers", "slowly", "tracked", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("before", "the", _D, "notices", "clearly", "marked", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("around", "every", _D, "reviews", "plainly", "listed", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", _D, "and", "each", _D, "framed", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", _D, "with", "their", _D, "flanked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "and", "this", _D, "shaded", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", _D, "beside", "every", _D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", _D, "near", "our", _D, "echoed", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", _D, "under", "that", _D, "masked", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", _D, "above", "the", _D, "shielded", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "behind", "one", _D, "guided", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", _D, "opened", "our", _D, "framed", "each"), starts_sentence=True),
            BridgeTemplate(("beside", "this", _D, "and", "our", _D, "stood", "the"), starts_sentence=True),
            BridgeTemplate(("behind", "that", _D, "and", "each", _D, "lay", "this"), starts_sentence=True),
            BridgeTemplate(("beneath", "our", _D, "near", "their", _D, "rested", "that"), starts_sentence=True),
            BridgeTemplate(("above", "one", _D, "beyond", "every", _D, "hung", "our"), starts_sentence=True),
            BridgeTemplate(("within", "their", _D, "below", "this", _D, "gleamed", "their"), starts_sentence=True),
            BridgeTemplate(("near", "every", _D, "and", "one", _D, "waited", "one"), starts_sentence=True),
            BridgeTemplate(("before", "the", _D, "around", "that", _D, "sat", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("throughout", "the", "quiet", "final", "act")),
        ClosingTail(("across", "the", "upper", "municipal", "balcony")),
        ClosingTail(("behind", "heavy", "crimson", "velvet", "drapes")),
        ClosingTail(("beneath", "cool", "slate", "stage", "lanterns")),
        ClosingTail(("with", "tidy", "and", "measured", "restraint")),
        ClosingTail(("into", "the", "damp", "evening", "drizzle")),
        ClosingTail(("patrons", "folded", "their", "creased", "playbills"), starts_sentence=True),
        ClosingTail(("our", _D, "offered", "no", "second", "encore"), starts_sentence=True),
        ClosingTail(("that", _D, "awaited", "intermission", "chimes"), starts_sentence=True),
        ClosingTail(("no", _D, "delayed", "the", "curtain"), starts_sentence=True),
    ),
)

validate_grammar_spec(GRAMMAR_V2)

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
        version: int = PROTOCOL_VERSION_V2,
    ) -> str:
        del cover_text
        gen = random.SystemRandom() if rng is None else rng
        if version == PROTOCOL_VERSION_V1:
            words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
            body = format_prose_paragraphs(words, rng=gen)
        else:
            body = render_grammatical_prose(slot_map, GRAMMAR_V2, rng=gen)
        seat_note = f"EDITION: Gallery Notice No. {gen.randint(12, 98)}"
        header = (
            _HEADER_LINES[0],
            seat_note,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

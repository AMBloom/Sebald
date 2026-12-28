"""Carrier 0x01 — Archival Correspondence (typed mid-century memorandum)."""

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
from sebald_core.crypto import CARRIER_CORRESPONDENCE, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("further", "to", "our", "earlier", "memorandum"),
    ("pursuant", "to", "the", "standing", "directive"),
    ("please", "accept", "this", "brief", "dispatch"),
    ("with", "reference", "to", "docket", "seven"),
    ("in", "reply", "to", "your", "inquiry"),
)

_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "the", "clerical", "desk", "has", "indexed", "the", "carbon", "copies",
        "and", "placed", "them", "inside", "the", "chronological", "binder",
    ),
    (
        "kindly", "forward", "any", "signed", "amendments", "by", "ordinary",
        "courier", "before", "the", "friday", "bell",
    ),
    (
        "we", "regret", "to", "confirm", "that", "two", "routing", "slips",
        "remained", "uninitialed", "during", "the", "morning", "audit",
    ),
    (
        "all", "blue", "ledger", "sheets", "were", "blotted", "dry", "and",
        "secured", "within", "the", "oak", "filing", "cabinet",
    ),
    (
        "the", "acting", "registrar", "noted", "your", "objection", "regarding",
        "postage", "stamps", "on", "outgoing", "envelopes",
    ),
    (
        "correspondence", "marked", "routine", "will", "wait", "upon", "the",
        "west", "annex", "table", "until", "monday", "noon",
    ),
    (
        "no", "additional", "stationery", "is", "required", "provided", "the",
        "typewriter", "ribbon", "lasts", "through", "november",
    ),
    (
        "duplicate", "receipts", "for", "lamp", "oil", "and", "twine", "have",
        "been", "verified", "against", "the", "petty", "cash", "book",
    ),
    (
        "should", "further", "clarification", "prove", "necessary", "please",
        "annotate", "the", "margin", "in", "slate", "pencil",
    ),
    (
        "the", "evening", "messenger", "departed", "promptly", "after", "the",
        "transom", "was", "latched", "against", "the", "harbor", "draft",
    ),
    (
        "our", "office", "maintains", "strict", "silence", "concerning",
        "matters", "awaiting", "formal", "committee", "endorsement",
    ),
    (
        "wax", "seals", "and", "brass", "weights", "were", "returned", "to",
        "the", "locked", "cupboard", "without", "incident",
    ),
    (
        "kindly", "acknowledge", "receipt", "by", "returning", "the", "lower",
        "stub", "under", "plain", "linen", "cover",
    ),
    (
        "the", "assistant", "stenographer", "corrected", "three", "minor",
        "typographical", "errors", "found", "in", "the", "prior", "folio",
    ),
)

validate_word_pool(_OPENING_SEEDS, _CLAUSES)

_D = DECOY_SLOT

GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=CARRIER_CORRESPONDENCE,
    slug="correspondence",
    openings=(
        BridgeTemplate(("beside", "our", _D, "waited", "this")),
        BridgeTemplate(("regarding", "the", _D, "stood", "each")),
        BridgeTemplate(("within", "their", _D, "remained", "that")),
        BridgeTemplate(("following", "that", _D, "rested", "our")),
        BridgeTemplate(("against", "this", _D, "stood", "every")),
        BridgeTemplate(("beneath", "one", _D, "waited", "the")),
        BridgeTemplate(("beside", "each", _D, "sat", "their")),
        BridgeTemplate(("concerning", "our", _D, "appeared", "one")),
        BridgeTemplate(("behind", "every", _D, "lay", "this")),
        BridgeTemplate(("inside", "the", _D, "leaned", "that")),
        BridgeTemplate(("beyond", "their", _D, "settled", "no")),
        BridgeTemplate(("near", "that", _D, "waited", "our")),
    ),
    bridges={
        2: (
            BridgeTemplate(("regarding", "the")),
            BridgeTemplate(("concerning", "this")),
            BridgeTemplate(("beside", "that")),
            BridgeTemplate(("within", "each")),
            BridgeTemplate(("inside", "our")),
            BridgeTemplate(("beneath", "their")),
            BridgeTemplate(("behind", "one")),
            BridgeTemplate(("bearing", "every")),
            BridgeTemplate(("noting", "the")),
            BridgeTemplate(("referencing", "this")),
            BridgeTemplate(("citing", "that")),
            BridgeTemplate(("forwarding", "each")),
            BridgeTemplate(("enclosing", "our")),
            BridgeTemplate(("reviewing", "their")),
        ),
        3: (
            BridgeTemplate(("filed", "inside", "the")),
            BridgeTemplate(("retained", "within", "this")),
            BridgeTemplate(("listed", "beneath", "that")),
            BridgeTemplate(("routed", "beside", "each")),
            BridgeTemplate(("copied", "behind", "our")),
            BridgeTemplate(("noted", "near", "their")),
            BridgeTemplate(("cited", "under", "one")),
            BridgeTemplate(("held", "above", "every")),
            BridgeTemplate(("politely", "forwarding", "the")),
            BridgeTemplate(("formally", "referencing", "this")),
            BridgeTemplate(("clerks", "acknowledged", "the"), starts_sentence=True),
            BridgeTemplate(("staff", "initialed", "this"), starts_sentence=True),
            BridgeTemplate(("officers", "retained", "each"), starts_sentence=True),
            BridgeTemplate(("couriers", "delivered", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", _D, "prompted", "this"), starts_sentence=True),
            BridgeTemplate(("our", _D, "enclosed", "that"), starts_sentence=True),
            BridgeTemplate(("that", _D, "endorsed", "each"), starts_sentence=True),
            BridgeTemplate(("this", _D, "amended", "the"), starts_sentence=True),
            BridgeTemplate(("each", _D, "preceded", "their"), starts_sentence=True),
            BridgeTemplate(("their", _D, "confirmed", "our"), starts_sentence=True),
            BridgeTemplate(("one", _D, "accompanied", "every"), starts_sentence=True),
            BridgeTemplate(("no", _D, "delayed", "one"), starts_sentence=True),
            BridgeTemplate(("and", "clerks", "copied", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "staff", "routed", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "officers", "cited", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "couriers", "held", "our"), comma_after_prev=True),
            BridgeTemplate(("kindly", "retained", "inside", "that")),
            BridgeTemplate(("duly", "attached", "beside", "every")),
            BridgeTemplate(("formally", "recorded", "beneath", "one")),
            BridgeTemplate(("quietly", "bound", "within", "their")),
        ),
        5: (
            BridgeTemplate(("and", "the", _D, "endorsed", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "our", _D, "retained", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "omitted", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "each", _D, "preceded", "the"), comma_after_prev=True),
            BridgeTemplate(("before", "their", _D, "enclosed", "one"), comma_after_prev=True),
            BridgeTemplate(("once", "this", _D, "confirmed", "our"), comma_after_prev=True),
            BridgeTemplate(("since", "one", _D, "amended", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", _D, "cited", "their"), comma_after_prev=True),
            BridgeTemplate(("as", "the", _D, "governed", "that"), comma_after_prev=True),
            BridgeTemplate(("when", "no", _D, "delayed", "this"), comma_after_prev=True),
            BridgeTemplate(("where", "our", _D, "listed", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", _D, "revoked", "one"), comma_after_prev=True),
            BridgeTemplate(("within", "the", _D, "sat", "our"), starts_sentence=True),
            BridgeTemplate(("beside", "this", _D, "waited", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", _D, "rested", "each"), starts_sentence=True),
            BridgeTemplate(("inside", "each", _D, "remained", "one"), starts_sentence=True),
            BridgeTemplate(("behind", "our", _D, "stood", "their"), starts_sentence=True),
            BridgeTemplate(("near", "their", _D, "appeared", "every"), starts_sentence=True),
            BridgeTemplate(("above", "one", _D, "waited", "that"), starts_sentence=True),
            BridgeTemplate(("against", "every", _D, "leaned", "this"), starts_sentence=True),
            BridgeTemplate(("our", _D, "duly", "confirmed", "the"), starts_sentence=True),
            BridgeTemplate(("that", _D, "formally", "noted", "our"), starts_sentence=True),
            BridgeTemplate(("this", _D, "briefly", "cited", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "promptly", "matched", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", _D, "waited", "inside", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "our", _D, "remained", "beside", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "each", _D, "rested", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "lay", "near", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "stood", "behind", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "sat", "within", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "leaned", "against", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "appeared", "under", "each"), comma_after_prev=True),
            BridgeTemplate(("each", _D, "awaited", "signature", "beside", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "held", "objections", "regarding", "this"), starts_sentence=True),
            BridgeTemplate(("that", _D, "bore", "initials", "inside", "that"), starts_sentence=True),
            BridgeTemplate(("this", _D, "needed", "postage", "beyond", "each"), starts_sentence=True),
            BridgeTemplate(("within", "that", _D, "clerks", "filed", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "staff", "bound", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("regarding", "one", _D, "officers", "noted", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "their", _D, "couriers", "kept", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("inside", "each", _D, "secretaries", "copied", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "our", _D, "auditors", "logged", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", _D, "waited", "quietly", "inside", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", _D, "remained", "sealed", "beside", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "rested", "neatly", "beneath", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "stood", "ready", "near", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "arrived", "intact", "within", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "stayed", "locked", "behind", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "lay", "flat", "under", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "settled", "dry", "above", "each"), comma_after_prev=True),
            BridgeTemplate(("within", "our", _D, "clerks", "duly", "filed", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "this", _D, "staff", "neatly", "copied", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "that", _D, "officers", "safely", "kept", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("inside", "each", _D, "readers", "briefly", "cited", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "their", _D, "couriers", "calmly", "held", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "one", _D, "auditors", "quietly", "logged", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "the", _D, "keepers", "clearly", "marked", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("under", "every", _D, "secretaries", "plainly", "noted", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", _D, "and", "each", _D, "preceded", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", _D, "with", "their", _D, "endorsed", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "and", "this", _D, "framed", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", _D, "beside", "every", _D, "matched", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", _D, "near", "our", _D, "amended", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", _D, "under", "that", _D, "cited", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", _D, "above", "the", _D, "covered", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "inside", "one", _D, "backed", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", _D, "arrived", "our", _D, "endorsed", "each"), starts_sentence=True),
            BridgeTemplate(("beside", "this", _D, "and", "our", _D, "waited", "the"), starts_sentence=True),
            BridgeTemplate(("within", "that", _D, "and", "each", _D, "lay", "this"), starts_sentence=True),
            BridgeTemplate(("beneath", "our", _D, "near", "their", _D, "rested", "that"), starts_sentence=True),
            BridgeTemplate(("inside", "one", _D, "above", "every", _D, "sat", "our"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "under", "this", _D, "stood", "their"), starts_sentence=True),
            BridgeTemplate(("near", "every", _D, "and", "one", _D, "remained", "one"), starts_sentence=True),
            BridgeTemplate(("above", "the", _D, "beyond", "that", _D, "hung", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("inside", "the", "chronological", "annex", "binder")),
        ClosingTail(("before", "friday", "noon", "courier", "dispatch")),
        ClosingTail(("beneath", "dry", "blotting", "paper", "overnight")),
        ClosingTail(("upon", "the", "west", "annex", "table")),
        ClosingTail(("until", "the", "next", "morning", "audit")),
        ClosingTail(("under", "plain", "unbleached", "linen", "cover")),
        ClosingTail(("clerks", "retained", "one", "duplicate", "copy"), starts_sentence=True),
        ClosingTail(("our", _D, "required", "no", "further", "postage"), starts_sentence=True),
        ClosingTail(("that", _D, "awaited", "quiet", "endorsement"), starts_sentence=True),
        ClosingTail(("no", _D, "warranted", "immediate", "reply"), starts_sentence=True),
    ),
)

validate_grammar_spec(GRAMMAR_V2)

_HEADER_LINES: tuple[str, ...] = (
    "V.F.D. // ARCHIVAL CORRESPONDENCE",
    "OFFICE: West Annex, Desk IV",
    "ROUTING: Internal Courier — Retain Duplicate",
)

_FOOTER_LINES: tuple[str, ...] = (
    "Signed, Acting Registrar — Copy retained in chronological binder.",
)


class CorrespondenceCarrier:
    """Mid-century typed archival memorandum / letter carrier (``0x01``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_CORRESPONDENCE,
        slug="correspondence",
        name="Archival Correspondence",
        description="Typed mid-century office memorandum with formal salutation and sign-off.",
        aesthetic_tags=("memorandum", "bureaucratic", "formal"),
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
        file_code = f"REF-W{gen.randint(100, 999)}-{gen.randint(10, 99)}"
        header = (
            _HEADER_LINES[0],
            f"FILE REF: {file_code}",
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

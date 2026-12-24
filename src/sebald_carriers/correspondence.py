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
from sebald_core.crypto import CARRIER_CORRESPONDENCE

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
    ) -> str:
        gen = random.SystemRandom() if rng is None else rng
        words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
        body = format_prose_paragraphs(words, rng=gen)
        file_code = f"REF-W{gen.randint(100, 999)}-{gen.randint(10, 99)}"
        header = (
            _HEADER_LINES[0],
            f"FILE REF: {file_code}",
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

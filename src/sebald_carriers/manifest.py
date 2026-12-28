"""Carrier 0x05 — Inventory Manifest / Errata Slip (warehouse audit addendum)."""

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
from sebald_core.crypto import CARRIER_MANIFEST, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.grammar import (
    DECOY_SLOT,
    BridgeTemplate,
    CarrierGrammarSpec,
    ClosingTail,
    render_grammatical_prose,
    validate_grammar_spec,
)

_OPENING_SEEDS: tuple[tuple[str, ...], ...] = (
    ("upon", "opening", "the", "north", "warehouse"),
    ("dock", "clerks", "inspected", "every", "crate"),
    ("reconciliation", "of", "the", "autumn", "ledger"),
    ("pending", "formal", "audit", "by", "clerks"),
    ("following", "receipt", "of", "barge", "four"),
)

_CLAUSES: tuple[tuple[str, ...], ...] = (
    (
        "three", "pine", "crates", "containing", "brass", "hinges", "arrived",
        "intact", "beneath", "tarred", "canvas", "covers", "at", "pier", "two",
    ),
    (
        "an", "errata", "slip", "amended", "the", "prior", "weight", "entry",
        "for", "coiled", "hemp", "rope", "and", "iron", "anchors",
    ),
    (
        "numbered", "stencil", "tags", "matched", "the", "carbon", "manifest",
        "except", "where", "salt", "spray", "blurred", "the", "lower", "ink",
    ),
    (
        "spare", "lantern", "chimneys", "were", "packed", "in", "wood",
        "shavings", "and", "moved", "to", "the", "dry", "mezzanine",
    ),
    (
        "the", "tally", "sheet", "recorded", "twelve", "bundles", "of",
        "waxed", "twine", "awaiting", "transfer", "to", "building", "west",
    ),
    (
        "damaged", "cedar", "slats", "on", "pallet", "nine", "were",
        "photographed", "and", "repaired", "before", "noon", "inspection",
    ),
    (
        "warehouse", "staff", "logged", "zero", "breakage", "among", "the",
        "glass", "carboys", "stored", "along", "the", "concrete", "aisle",
    ),
    (
        "one", "unmarked", "tin", "trunk", "was", "placed", "under",
        "temporary", "custody", "pending", "verification", "of", "its", "bill",
    ),
    (
        "customs", "clerks", "stamped", "the", "outer", "folio", "after",
        "checking", "the", "copper", "seals", "against", "our", "register",
    ),
    (
        "chalk", "tallies", "along", "the", "sliding", "timber", "door",
        "were", "copied", "into", "permanent", "ink", "at", "closing",
    ),
    (
        "surplus", "canvas", "sacks", "and", "folded", "tarpaulins", "now",
        "occupy", "bay", "four", "beside", "the", "freight", "scale",
    ),
    (
        "all", "corrected", "figures", "must", "bear", "both", "clerk",
        "initials", "and", "the", "date", "of", "dock", "delivery",
    ),
    (
        "crates", "bound", "for", "the", "inland", "depot", "were",
        "weighed", "twice", "to", "confirm", "proper", "carriage", "balance",
    ),
    (
        "the", "final", "reconciliation", "sheet", "awaits", "countersignature",
        "from", "the", "senior", "auditor", "before", "archival", "binding",
    ),
)

validate_word_pool(_OPENING_SEEDS, _CLAUSES)

_D = DECOY_SLOT

GRAMMAR_V2 = CarrierGrammarSpec(
    carrier_id=CARRIER_MANIFEST,
    slug="manifest",
    openings=(
        BridgeTemplate(("inside", "the", _D, "rested", "this")),
        BridgeTemplate(("beneath", "our", _D, "waited", "that")),
        BridgeTemplate(("beside", "each", _D, "stood", "the")),
        BridgeTemplate(("along", "their", _D, "rested", "one")),
        BridgeTemplate(("within", "that", _D, "lay", "our")),
        BridgeTemplate(("behind", "this", _D, "sat", "every")),
        BridgeTemplate(("near", "one", _D, "leaned", "their")),
        BridgeTemplate(("above", "every", _D, "hung", "the")),
        BridgeTemplate(("against", "the", _D, "leaned", "this")),
        BridgeTemplate(("below", "our", _D, "settled", "each")),
        BridgeTemplate(("across", "their", _D, "waited", "that")),
        BridgeTemplate(("around", "the", _D, "stood", "one")),
    ),
    bridges={
        2: (
            BridgeTemplate(("inside", "the")),
            BridgeTemplate(("beneath", "this")),
            BridgeTemplate(("beside", "that")),
            BridgeTemplate(("within", "each")),
            BridgeTemplate(("along", "our")),
            BridgeTemplate(("behind", "their")),
            BridgeTemplate(("near", "one")),
            BridgeTemplate(("bearing", "every")),
            BridgeTemplate(("containing", "the")),
            BridgeTemplate(("matching", "this")),
            BridgeTemplate(("tagging", "that")),
            BridgeTemplate(("marking", "each")),
            BridgeTemplate(("above", "our")),
            BridgeTemplate(("against", "their")),
        ),
        3: (
            BridgeTemplate(("stacked", "inside", "the")),
            BridgeTemplate(("packed", "beneath", "this")),
            BridgeTemplate(("logged", "beside", "that")),
            BridgeTemplate(("stored", "within", "each")),
            BridgeTemplate(("placed", "along", "our")),
            BridgeTemplate(("held", "behind", "their")),
            BridgeTemplate(("weighed", "near", "one")),
            BridgeTemplate(("strapped", "above", "every")),
            BridgeTemplate(("clearly", "matching", "the")),
            BridgeTemplate(("neatly", "bearing", "this")),
            BridgeTemplate(("clerks", "tallied", "the"), starts_sentence=True),
            BridgeTemplate(("loaders", "inspected", "this"), starts_sentence=True),
            BridgeTemplate(("auditors", "weighed", "each"), starts_sentence=True),
            BridgeTemplate(("stewards", "logged", "our"), starts_sentence=True),
        ),
        4: (
            BridgeTemplate(("the", _D, "matched", "this"), starts_sentence=True),
            BridgeTemplate(("this", _D, "contained", "our"), starts_sentence=True),
            BridgeTemplate(("that", _D, "tallied", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "marked", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "bordered", "their"), starts_sentence=True),
            BridgeTemplate(("their", _D, "flanked", "every"), starts_sentence=True),
            BridgeTemplate(("one", _D, "balanced", "that"), starts_sentence=True),
            BridgeTemplate(("no", _D, "damaged", "one"), starts_sentence=True),
            BridgeTemplate(("and", "clerks", "tagged", "the"), comma_after_prev=True),
            BridgeTemplate(("while", "loaders", "checked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "auditors", "logged", "each"), comma_after_prev=True),
            BridgeTemplate(("though", "stewards", "weighed", "our"), comma_after_prev=True),
            BridgeTemplate(("safely", "stacked", "inside", "that")),
            BridgeTemplate(("tightly", "strapped", "beneath", "every")),
            BridgeTemplate(("clearly", "stenciled", "beside", "one")),
            BridgeTemplate(("plainly", "listed", "within", "their")),
        ),
        5: (
            BridgeTemplate(("while", "the", _D, "matched", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "that", _D, "tallied", "each"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "cleared", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "each", _D, "marked", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "their", _D, "moved", "that"), comma_after_prev=True),
            BridgeTemplate(("once", "this", _D, "passed", "our"), comma_after_prev=True),
            BridgeTemplate(("where", "one", _D, "bounded", "every"), comma_after_prev=True),
            BridgeTemplate(("until", "every", _D, "reached", "the"), comma_after_prev=True),
            BridgeTemplate(("as", "the", _D, "balanced", "their"), comma_after_prev=True),
            BridgeTemplate(("since", "no", _D, "delayed", "this"), comma_after_prev=True),
            BridgeTemplate(("when", "our", _D, "covered", "each"), comma_after_prev=True),
            BridgeTemplate(("unless", "that", _D, "shifted", "one"), comma_after_prev=True),
            BridgeTemplate(("inside", "the", _D, "waited", "our"), starts_sentence=True),
            BridgeTemplate(("beneath", "this", _D, "rested", "the"), starts_sentence=True),
            BridgeTemplate(("beside", "that", _D, "stood", "each"), starts_sentence=True),
            BridgeTemplate(("within", "each", _D, "lay", "one"), starts_sentence=True),
            BridgeTemplate(("along", "our", _D, "sat", "their"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "leaned", "every"), starts_sentence=True),
            BridgeTemplate(("near", "one", _D, "settled", "that"), starts_sentence=True),
            BridgeTemplate(("above", "every", _D, "hung", "this"), starts_sentence=True),
            BridgeTemplate(("the", _D, "clearly", "matched", "the"), starts_sentence=True),
            BridgeTemplate(("that", _D, "plainly", "listed", "our"), starts_sentence=True),
            BridgeTemplate(("this", _D, "briefly", "held", "each"), starts_sentence=True),
            BridgeTemplate(("each", _D, "neatly", "tracked", "no"), starts_sentence=True),
        ),
        6: (
            BridgeTemplate(("and", "the", _D, "waited", "inside", "this"), comma_after_prev=True),
            BridgeTemplate(("while", "each", _D, "rested", "beneath", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "stood", "beside", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "stayed", "within", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "sat", "along", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "leaned", "behind", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "settled", "near", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "hung", "above", "each"), comma_after_prev=True),
            BridgeTemplate(("each", _D, "awaited", "tallying", "inside", "the"), starts_sentence=True),
            BridgeTemplate(("our", _D, "bore", "weights", "beneath", "this"), starts_sentence=True),
            BridgeTemplate(("that", _D, "held", "parcels", "beside", "that"), starts_sentence=True),
            BridgeTemplate(("this", _D, "needed", "tags", "within", "each"), starts_sentence=True),
            BridgeTemplate(("inside", "that", _D, "clerks", "logged", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "this", _D, "loaders", "stacked", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "one", _D, "auditors", "checked", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("along", "their", _D, "stewards", "counted", "no"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "sheets", "listed", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "our", _D, "chalk", "cited", "this"), starts_sentence=True, comma_after=(2,)),
        ),
        7: (
            BridgeTemplate(("while", "the", _D, "waited", "safely", "inside", "this"), comma_after_prev=True),
            BridgeTemplate(("and", "each", _D, "rested", "intact", "beneath", "that"), comma_after_prev=True),
            BridgeTemplate(("yet", "our", _D, "stood", "upright", "beside", "the"), comma_after_prev=True),
            BridgeTemplate(("though", "their", _D, "stayed", "dry", "within", "one"), comma_after_prev=True),
            BridgeTemplate(("before", "one", _D, "moved", "cleanly", "along", "every"), comma_after_prev=True),
            BridgeTemplate(("since", "that", _D, "leaned", "firmly", "behind", "our"), comma_after_prev=True),
            BridgeTemplate(("when", "this", _D, "settled", "flat", "near", "their"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "hung", "tightly", "above", "each"), comma_after_prev=True),
            BridgeTemplate(("inside", "our", _D, "clerks", "firmly", "lashed", "that"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beneath", "this", _D, "loaders", "neatly", "stacked", "the"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("beside", "that", _D, "auditors", "safely", "logged", "this"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("within", "each", _D, "stewards", "briefly", "tagged", "our"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("along", "their", _D, "sheets", "clearly", "listed", "every"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("behind", "one", _D, "keepers", "calmly", "held", "their"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("near", "the", _D, "crews", "quietly", "weighed", "one"), starts_sentence=True, comma_after=(2,)),
            BridgeTemplate(("above", "every", _D, "marks", "plainly", "noted", "no"), starts_sentence=True, comma_after=(2,)),
        ),
        8: (
            BridgeTemplate(("while", "the", _D, "and", "each", _D, "matched", "the"), comma_after_prev=True),
            BridgeTemplate(("and", "our", _D, "with", "their", _D, "flanked", "this"), comma_after_prev=True),
            BridgeTemplate(("yet", "that", _D, "and", "this", _D, "balanced", "that"), comma_after_prev=True),
            BridgeTemplate(("though", "one", _D, "beside", "every", _D, "marked", "each"), comma_after_prev=True),
            BridgeTemplate(("before", "this", _D, "near", "our", _D, "bounded", "one"), comma_after_prev=True),
            BridgeTemplate(("since", "each", _D, "under", "that", _D, "covered", "their"), comma_after_prev=True),
            BridgeTemplate(("when", "their", _D, "above", "the", _D, "shielded", "our"), comma_after_prev=True),
            BridgeTemplate(("once", "every", _D, "inside", "one", _D, "tagged", "every"), comma_after_prev=True),
            BridgeTemplate(("after", "the", _D, "cleared", "our", _D, "matched", "each"), starts_sentence=True),
            BridgeTemplate(("inside", "this", _D, "and", "our", _D, "waited", "the"), starts_sentence=True),
            BridgeTemplate(("beneath", "that", _D, "and", "each", _D, "rested", "this"), starts_sentence=True),
            BridgeTemplate(("beside", "our", _D, "near", "their", _D, "stood", "that"), starts_sentence=True),
            BridgeTemplate(("within", "one", _D, "above", "every", _D, "lay", "our"), starts_sentence=True),
            BridgeTemplate(("behind", "their", _D, "below", "this", _D, "sat", "their"), starts_sentence=True),
            BridgeTemplate(("along", "every", _D, "and", "one", _D, "leaned", "one"), starts_sentence=True),
            BridgeTemplate(("above", "the", _D, "against", "that", _D, "hung", "no"), starts_sentence=True),
        ),
    },
    closing_tails=(
        ClosingTail(("along", "the", "dry", "concrete", "aisle")),
        ClosingTail(("upon", "the", "locked", "warehouse", "mezzanine")),
        ClosingTail(("before", "the", "closing", "hour", "bell")),
        ClosingTail(("beneath", "tarred", "canvas", "near", "dock")),
        ClosingTail(("during", "the", "routine", "morning", "audit")),
        ClosingTail(("prior", "to", "inland", "rail", "transfer")),
        ClosingTail(("clerks", "filed", "the", "written", "errata"), starts_sentence=True),
        ClosingTail(("our", _D, "passed", "final", "reconciliation"), starts_sentence=True),
        ClosingTail(("that", _D, "awaited", "dock", "clearance"), starts_sentence=True),
        ClosingTail(("no", _D, "showed", "any", "discrepancy"), starts_sentence=True),
    ),
)

validate_grammar_spec(GRAMMAR_V2)

_HEADER_LINES: tuple[str, ...] = (
    "V.F.D. // INVENTORY MANIFEST",
    "LEDGER: Wharf & Warehouse Audit",
    "STATUS: Pending final reconciliation",
)

_FOOTER_LINES: tuple[str, ...] = (
    "Any discrepancy requires written errata initialed by the warehouse clerk.",
)


class ManifestCarrier:
    """Warehouse inventory manifest and errata slip carrier (``0x05``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_MANIFEST,
        slug="manifest",
        name="Inventory Manifest / Errata Slip",
        description="Warehouse audit catalog addendum with crate notes and errata framing.",
        aesthetic_tags=("manifest", "inventory", "errata"),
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
        lot_code = f"DOCKET: W-{gen.randint(1000, 9999)}"
        header = (
            _HEADER_LINES[0],
            lot_code,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

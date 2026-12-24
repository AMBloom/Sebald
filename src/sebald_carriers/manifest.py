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
from sebald_core.crypto import CARRIER_MANIFEST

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
    ) -> str:
        gen = random.SystemRandom() if rng is None else rng
        words = weave_tokens(slot_map, _OPENING_SEEDS, _CLAUSES, rng=gen)
        body = format_prose_paragraphs(words, rng=gen)
        lot_code = f"DOCKET: W-{gen.randint(1000, 9999)}"
        header = (
            _HEADER_LINES[0],
            lot_code,
            _HEADER_LINES[1],
            _HEADER_LINES[2],
        )
        return frame_document(header, body, _FOOTER_LINES)

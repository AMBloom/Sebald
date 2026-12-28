"""Carrier 0xFE — Custom Cover Mode (unframed, span-preserving user prose weaver)."""

from __future__ import annotations

import random
from collections.abc import Mapping

from sebald_carriers.base import CarrierInfo
from sebald_core.crypto import CARRIER_CUSTOM_COVER, PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2
from sebald_core.errors import BudgetError, ConfigError
from sebald_core.tokenize import normalize_cover_text, tokenize_with_spans


def _apply_case_style(original: str, codeword: str) -> str:
    """Preserve leading capitalization or ALL-CAPS style from the replaced token."""
    if len(original) > 1 and original.isupper():
        return codeword.upper()
    if original[:1].isupper():
        return codeword.capitalize()
    return codeword


class CustomCoverCarrier:
    """User-supplied custom cover text weaver (``0xFE``).

    Outputs unframed prose (no ``BEGIN/END DISPATCH BODY`` markers or ``V.F.D.``
    chrome) so user drafts remain inconspicuous while preserving original
    punctuation, line breaks, and token capitalization.
    """

    info = CarrierInfo(
        carrier_id=CARRIER_CUSTOM_COVER,
        slug="custom",
        name="Custom Cover Mode",
        description=(
            "Preserves user prose via wire version 0x20 positional weaving over lexicon_v1 "
            "(not 0x21 grammatical blending)."
        ),
        aesthetic_tags=("custom", "bring-your-own", "unframed", "wire-0x20"),
        requires_cover_text=True,
        protocol_version=PROTOCOL_VERSION_V1,
    )

    def render(
        self,
        slot_map: Mapping[int, str],
        *,
        cover_text: str | None = None,
        rng: random.Random | None = None,
        version: int = PROTOCOL_VERSION_V1,
    ) -> str:
        del rng
        if version == PROTOCOL_VERSION_V2:
            raise ConfigError(
                "Custom cover mode (0xFE) is restricted to wire version 0x20 positional weaving."
            )
        if cover_text is None:
            raise ConfigError("Custom cover mode (0xFE) requires cover text (--cover-file).")
        if not slot_map:
            raise ValueError("slot_map must not be empty.")

        cleaned = normalize_cover_text(cover_text)
        spans = tokenize_with_spans(cleaned)

        required_words = max(slot_map) + 1
        available_words = len(spans)
        if available_words < required_words:
            shortfall = required_words - available_words
            raise BudgetError(
                f"Custom cover text is too short: available_words={available_words}, "
                f"required_words={required_words} (need {shortfall} more words)."
            )

        out = cleaned
        for pos in sorted(slot_map, reverse=True):
            span = spans[pos]
            original = cleaned[span.start : span.end]
            replacement = _apply_case_style(original, slot_map[pos])
            out = out[: span.start] + replacement + out[span.end :]
        return out

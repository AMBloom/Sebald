"""Sebald 2.0 media-format carrier registry and dispatch helpers (V.F.D.)."""

from __future__ import annotations

import random
from collections.abc import Mapping

from sebald_carriers.base import Carrier, CarrierInfo
from sebald_carriers.correspondence import CorrespondenceCarrier
from sebald_carriers.culinary import CulinaryCarrier
from sebald_carriers.custom import CustomCoverCarrier
from sebald_carriers.field_log import FieldLogCarrier
from sebald_carriers.manifest import ManifestCarrier
from sebald_carriers.playbill import PlaybillCarrier
from sebald_core.crypto import (
    CARRIER_NEUTRAL_PROSE,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    default_version_for_carrier,
)
from sebald_core.errors import ConfigError
from sebald_core.filler import render_neutral_prose, render_neutral_prose_v2
from sebald_core.stego import EncodeResult, encode_dispatch


class NeutralProseCarrier:
    """Default unframed neutral archival prose carrier (``0x00``)."""

    info = CarrierInfo(
        carrier_id=CARRIER_NEUTRAL_PROSE,
        slug="neutral",
        name="Neutral Archival Prose",
        description="Unframed archival paragraphs using 0x21 grammatical blending (no boundary markers).",
        aesthetic_tags=("neutral", "baseline", "unframed"),
        protocol_version=PROTOCOL_VERSION_V2,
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
        if version == PROTOCOL_VERSION_V1:
            return render_neutral_prose(slot_map, rng=rng)
        return render_neutral_prose_v2(slot_map, rng=rng)


_REGISTERED_CARRIERS: tuple[Carrier, ...] = (
    NeutralProseCarrier(),
    CorrespondenceCarrier(),
    FieldLogCarrier(),
    PlaybillCarrier(),
    CulinaryCarrier(),
    ManifestCarrier(),
    CustomCoverCarrier(),
)

CARRIERS_BY_ID: dict[int, Carrier] = {
    carrier.info.carrier_id: carrier for carrier in _REGISTERED_CARRIERS
}
CARRIERS_BY_SLUG: dict[str, Carrier] = {
    carrier.info.slug: carrier for carrier in _REGISTERED_CARRIERS
}


def list_carriers() -> tuple[Carrier, ...]:
    """Return all registered carriers in canonical display order."""
    return _REGISTERED_CARRIERS


def get_carrier(carrier_id: int) -> Carrier:
    """Return the registered carrier matching ``carrier_id`` or raise ``ConfigError``."""
    carrier = CARRIERS_BY_ID.get(carrier_id)
    if carrier is None:
        raise ConfigError(f"Unknown carrier_id: 0x{carrier_id:02x}.")
    return carrier


def resolve_carrier(selector: str) -> Carrier:
    """Resolve a carrier by CLI slug (case-insensitive) or hex ID (e.g., ``0x01``, ``0XFE``)."""
    raw = selector.strip().lower()
    if raw in CARRIERS_BY_SLUG:
        return CARRIERS_BY_SLUG[raw]

    if raw.startswith("0x"):
        try:
            cid = int(raw, 16)
        except ValueError as exc:
            raise ConfigError(f"Invalid carrier format selector: {selector!r}.") from exc
        if cid in CARRIERS_BY_ID:
            return CARRIERS_BY_ID[cid]

    raise ConfigError(f"Unknown carrier format selector: {selector!r}.")


def encode_with_carrier(
    plaintext: str,
    passphrase: str,
    *,
    format_selector: str = "neutral",
    cover_text: str | None = None,
    bucket_override: int | None = None,
    version: int | None = None,
    rng: random.Random | None = None,
) -> EncodeResult:
    """Resolve carrier, validate cover-text rules, and encode a Sebald 2.0 dispatch."""
    carrier = resolve_carrier(format_selector)
    if carrier.info.requires_cover_text and cover_text is None:
        raise ConfigError(
            f"Format '{carrier.info.slug}' (0x{carrier.info.carrier_id:02x}) "
            "requires cover text (--cover-file)."
        )
    if not carrier.info.requires_cover_text and cover_text is not None:
        raise ConfigError(
            f"Format '{carrier.info.slug}' (0x{carrier.info.carrier_id:02x}) "
            "does not accept --cover-file."
        )

    resolved_version = (
        default_version_for_carrier(carrier.info.carrier_id) if version is None else version
    )
    if resolved_version == PROTOCOL_VERSION_V2 and carrier.info.requires_cover_text:
        raise ConfigError(
            "Custom cover mode (0xFE) is restricted to wire version 0x20 positional weaving."
        )

    return encode_dispatch(
        plaintext,
        passphrase,
        carrier_id=carrier.info.carrier_id,
        bucket_override=bucket_override,
        version=resolved_version,
        renderer=lambda slot_map: carrier.render(
            slot_map,
            cover_text=cover_text,
            rng=rng,
            version=resolved_version,
        ),
        rng=rng,
    )


__all__ = [
    "CARRIERS_BY_ID",
    "CARRIERS_BY_SLUG",
    "Carrier",
    "CarrierInfo",
    "CorrespondenceCarrier",
    "CulinaryCarrier",
    "CustomCoverCarrier",
    "FieldLogCarrier",
    "ManifestCarrier",
    "NeutralProseCarrier",
    "PlaybillCarrier",
    "encode_with_carrier",
    "get_carrier",
    "list_carriers",
    "resolve_carrier",
]

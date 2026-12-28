"""11-bit steganographic packing, keyed variable stride, and encode/decode codec.

Big-endian bit-packing layout (bit 0 = MSB of byte 0):
  For N bytes (8*N bits):
    slot_count S = ceil(8 * N / 11) = (8 * N + 10) // 11
    trailing pad P = 11 * S - 8 * N   (0 <= P <= 10; MUST be all zero on decode)
    padded = int.from_bytes(data, "big") << P
    slots[i] = (padded >> ((S - 1 - i) * 11)) & 0x7FF   for i in 0..S-1

Example — 19-byte Preamble (152 data bits -> 14 slots = 154 bits, P = 2 pad bits):
  slot[0]  = (byte[0] << 3) | (byte[1] >> 5)
  slot[1]  = ((byte[1] & 0x1F) << 6) | (byte[2] >> 2)
  ...
  slot[13] = ((byte[17] & 0x01) << 10) | (byte[18] << 2) | 0b00
"""

from __future__ import annotations

import random
import struct
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from sebald_core.crypto import (
    ALLOWED_V1_CARRIER_IDS,
    ALLOWED_V2_CARRIER_IDS,
    BUCKET_SIZES,
    CARRIER_NEUTRAL_PROSE,
    PREAMBLE_BYTES,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    DecodedPayload,
    Preamble,
    decrypt_frame,
    derive_root_key,
    encrypt_envelope,
    expand_subkeys,
    hmac_sha256,
    parse_and_validate_preamble,
    validate_passphrase,
    wire_frame_size,
)
from sebald_core.errors import ConfigError, SebaldVerificationError
from sebald_core.filler import render_neutral_prose, render_neutral_prose_v2
from sebald_core.lexicon import (
    LEXICON_SIZE,
    canonical_index_map,
    canonical_index_map_v2,
    load_lexicon,
    load_lexicon_v2,
    permute_lexicon,
)
from sebald_core.tokenize import extract_dispatch_body, tokenize

BITS_PER_SLOT: int = 11
SLOT_MASK: int = (1 << BITS_PER_SLOT) - 1  # 0x7FF (2047)
PREAMBLE_SLOTS: int = 14
PREAMBLE_STRIDE: int = 6
STRIDE_MIN: int = 3
STRIDE_MAX: int = 9
STRIDE_SPAN: int = STRIDE_MAX - STRIDE_MIN + 1  # 7
STRIDE_REJECT_LIMIT: int = (256 // STRIDE_SPAN) * STRIDE_SPAN  # 252

_TIER_NAMES: dict[int, str] = {
    0: "Micro",
    1: "Standard",
    2: "Extended",
    3: "Maximum",
}


@dataclass(frozen=True, slots=True)
class CapacityTier:
    """Computed capacity metrics for one bucket tier."""

    name: str
    bucket_id: int
    max_plaintext_bytes: int
    wire_bytes: int
    payload_slots: int
    payload_pad_bits: int
    total_slots: int
    mean_words: int
    worst_case_words: int


@dataclass(frozen=True, slots=True)
class EncodeResult:
    """Result returned by ``encode_dispatch``."""

    dispatch_text: str
    bucket_size: int
    carrier_id: int
    preamble_positions: tuple[int, ...]
    payload_positions: tuple[int, ...]
    total_tokens: int
    version: int = PROTOCOL_VERSION_V2


def slots_for_bytes(byte_len: int) -> tuple[int, int]:
    """Return ``(slot_count, trailing_pad_bits)`` for ``byte_len`` bytes at 11 bits/slot."""
    total_bits = byte_len * 8
    slot_count = (total_bits + BITS_PER_SLOT - 1) // BITS_PER_SLOT
    pad_bits = slot_count * BITS_PER_SLOT - total_bits
    return slot_count, pad_bits


def capacity_table() -> tuple[CapacityTier, ...]:
    """Compute capacity tiers from the canonical wire-frame and stride constants."""
    mean_stride = (STRIDE_MIN + STRIDE_MAX) // 2  # 6
    tiers: list[CapacityTier] = []
    for bid in sorted(BUCKET_SIZES):
        max_bytes = BUCKET_SIZES[bid]
        w_bytes = wire_frame_size(max_bytes)
        p_slots, p_pad = slots_for_bytes(w_bytes)
        total_slots = PREAMBLE_SLOTS + p_slots
        mean_words = PREAMBLE_SLOTS * PREAMBLE_STRIDE + p_slots * mean_stride
        worst_words = PREAMBLE_SLOTS * PREAMBLE_STRIDE + p_slots * STRIDE_MAX
        tiers.append(
            CapacityTier(
                name=_TIER_NAMES[bid],
                bucket_id=bid,
                max_plaintext_bytes=max_bytes,
                wire_bytes=w_bytes,
                payload_slots=p_slots,
                payload_pad_bits=p_pad,
                total_slots=total_slots,
                mean_words=mean_words,
                worst_case_words=worst_words,
            )
        )
    return tuple(tiers)


def pack_bytes_to_slots(data: bytes) -> list[int]:
    """Pack ``data`` into big-endian 11-bit slot indices with zero trailing pad bits."""
    slot_count, pad_bits = slots_for_bytes(len(data))
    padded = int.from_bytes(data, "big") << pad_bits
    return [
        (padded >> ((slot_count - 1 - i) * BITS_PER_SLOT)) & SLOT_MASK
        for i in range(slot_count)
    ]


def unpack_slots_to_bytes(slots: Sequence[int], expected_byte_len: int) -> bytes:
    """Unpack big-endian 11-bit slot indices and enforce zero trailing pad bits."""
    expected_slots, pad_bits = slots_for_bytes(expected_byte_len)
    if len(slots) != expected_slots:
        raise SebaldVerificationError()

    acc = 0
    for slot in slots:
        if not (0 <= slot < LEXICON_SIZE):
            raise SebaldVerificationError()
        acc = (acc << BITS_PER_SLOT) | slot

    if pad_bits > 0 and (acc & ((1 << pad_bits) - 1)) != 0:
        raise SebaldVerificationError()

    return (acc >> pad_bits).to_bytes(expected_byte_len, "big")


def preamble_positions(stride: int = PREAMBLE_STRIDE) -> tuple[int, ...]:
    """Return fixed 0-based token indices for the 14 preamble slots."""
    return tuple((k + 1) * stride - 1 for k in range(PREAMBLE_SLOTS))


def sample_stride(stride_key: bytes, slot_index: int) -> int:
    """Uniformly sample hop distance in ``[3, 9]`` via HMAC-SHA256 rejection sampling."""
    counter = 0
    while True:
        msg = (
            struct.pack(">I", slot_index)
            if counter == 0
            else struct.pack(">II", slot_index, counter)
        )
        digest = hmac_sha256(stride_key, msg)
        for byte in digest:
            if byte < STRIDE_REJECT_LIMIT:
                return STRIDE_MIN + (byte % STRIDE_SPAN)
        counter += 1


def payload_positions(
    stride_key: bytes,
    payload_slot_count: int,
    start_pos: int | None = None,
) -> tuple[int, ...]:
    """Return keyed variable-stride 0-based token indices for payload slots."""
    pos = preamble_positions()[-1] if start_pos is None else start_pos
    positions: list[int] = []
    for idx in range(payload_slot_count):
        pos += sample_stride(stride_key, idx)
        positions.append(pos)
    return tuple(positions)


def _try_resolve_preamble_for_version(
    preamble_tokens: Sequence[str],
    index_map: Mapping[str, int],
    *,
    expected_version: int,
    allowed_carriers: frozenset[int],
) -> Preamble | None:
    slots: list[int] = []
    for tok in preamble_tokens:
        idx = index_map.get(tok)
        if idx is None:
            return None
        slots.append(idx)

    try:
        raw_preamble = unpack_slots_to_bytes(slots, PREAMBLE_BYTES)
        return parse_and_validate_preamble(
            raw_preamble,
            expected_version=expected_version,
            allowed_carriers=allowed_carriers,
        )
    except SebaldVerificationError:
        return None


def resolve_preamble_pre_kdf(preamble_tokens: Sequence[str]) -> Preamble:
    """Resolve 14 preamble tokens strictly before invoking Argon2id.

    Resolution order:
      1. v2 (0x21) via ``lexicon_v2_nouns`` (``carrier_id`` in ``0x00..0x05``)
      2. v1 (0x20) via ``lexicon_v1`` (``carrier_id`` in ``0x00..0x05, 0xFE``)

    If neither validates pre-KDF, raises ``SebaldVerificationError("Verification failed.")``
    with zero Argon2id invocations.
    """
    cand_v2 = _try_resolve_preamble_for_version(
        preamble_tokens,
        canonical_index_map_v2(),
        expected_version=PROTOCOL_VERSION_V2,
        allowed_carriers=ALLOWED_V2_CARRIER_IDS,
    )
    if cand_v2 is not None:
        return cand_v2

    cand_v1 = _try_resolve_preamble_for_version(
        preamble_tokens,
        canonical_index_map(),
        expected_version=PROTOCOL_VERSION_V1,
        allowed_carriers=ALLOWED_V1_CARRIER_IDS,
    )
    if cand_v1 is not None:
        return cand_v1

    raise SebaldVerificationError() from None


def encode_dispatch(
    plaintext: str,
    passphrase: str,
    *,
    carrier_id: int = CARRIER_NEUTRAL_PROSE,
    bucket_override: int | None = None,
    version: int | None = None,
    renderer: Callable[[Mapping[int, str]], str] | None = None,
    rng: random.Random | None = None,
) -> EncodeResult:
    """Encrypt and weave ``plaintext`` into archival dispatch prose."""
    if renderer is None and carrier_id != CARRIER_NEUTRAL_PROSE:
        raise ConfigError(f"Carrier 0x{carrier_id:02x} requires an explicit renderer.")

    envelope = encrypt_envelope(
        plaintext,
        passphrase,
        carrier_id=carrier_id,
        bucket_override=bucket_override,
        version=version,
    )

    is_v2 = envelope.preamble.version == PROTOCOL_VERSION_V2
    canonical_words = load_lexicon_v2() if is_v2 else load_lexicon()
    permuted_words, _ = permute_lexicon(envelope.keys.lex_perm_key, canonical_words)

    pre_slots = pack_bytes_to_slots(envelope.preamble.raw)
    pre_pos = preamble_positions()

    pay_slots = pack_bytes_to_slots(envelope.wire_frame)
    pay_pos = payload_positions(envelope.keys.stride_key, len(pay_slots), start_pos=pre_pos[-1])

    slot_map: dict[int, str] = {}
    for pos, slot_idx in zip(pre_pos, pre_slots, strict=True):
        slot_map[pos] = canonical_words[slot_idx]
    for pos, slot_idx in zip(pay_pos, pay_slots, strict=True):
        slot_map[pos] = permuted_words[slot_idx]

    if renderer is None:
        dispatch_text = (
            render_neutral_prose_v2(slot_map, rng=rng)
            if is_v2
            else render_neutral_prose(slot_map, rng=rng)
        )
    else:
        dispatch_text = renderer(slot_map)

    # Self-verify slot alignment using the exact canonical decoder boundary + tokenizer.
    tokens = tokenize(extract_dispatch_body(dispatch_text))
    for pos, expected_word in slot_map.items():
        if pos >= len(tokens) or tokens[pos] != expected_word:
            raise RuntimeError("Internal encoder slot alignment check failed.")

    return EncodeResult(
        dispatch_text=dispatch_text,
        bucket_size=envelope.preamble.bucket_size,
        carrier_id=envelope.preamble.carrier_id,
        preamble_positions=pre_pos,
        payload_positions=pay_pos,
        total_tokens=len(tokens),
        version=envelope.preamble.version,
    )


def decode_dispatch(text: str, passphrase: str) -> DecodedPayload:
    """Extract, authenticate, and decrypt a Sebald 2.0 dispatch (0x21 or 0x20).

    Pre-KDF parameter validation runs strictly before ``derive_root_key``.
    All verification, pad-bit, truncation, and lookup failures raise the
    identical ``SebaldVerificationError("Verification failed.")``.
    """
    validate_passphrase(passphrase)

    tokens = tokenize(extract_dispatch_body(text))
    pre_pos = preamble_positions()
    if len(tokens) <= pre_pos[-1]:
        raise SebaldVerificationError()

    # Pre-KDF dual-version allowlist gate (Argon2id MUST NOT be called if this fails).
    preamble = resolve_preamble_pre_kdf([tokens[pos] for pos in pre_pos])

    root_key = derive_root_key(passphrase, preamble.salt, preamble.kdf_profile)
    keys = expand_subkeys(root_key)

    w_len = wire_frame_size(preamble.bucket_size)
    pay_slot_count, _ = slots_for_bytes(w_len)
    pay_pos = payload_positions(keys.stride_key, pay_slot_count, start_pos=pre_pos[-1])

    if len(tokens) <= pay_pos[-1]:
        raise SebaldVerificationError()

    base_words = load_lexicon_v2() if preamble.version == PROTOCOL_VERSION_V2 else load_lexicon()
    _, perm_map = permute_lexicon(keys.lex_perm_key, words=base_words)
    pay_slots: list[int] = []
    for pos in pay_pos:
        idx = perm_map.get(tokens[pos])
        if idx is None:
            raise SebaldVerificationError()
        pay_slots.append(idx)

    wire_frame = unpack_slots_to_bytes(pay_slots, w_len)
    return decrypt_frame(preamble, wire_frame, keys.enc_key)

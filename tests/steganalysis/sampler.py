"""Fast, statistically identical 0x20 dispatch sampler for steganalysis baselines.

Bypasses repeated Argon2id calls by sampling a fresh random 32-byte root key
and random wire frame of exact ``wire_frame_size(bucket_size)`` bytes, then
runs the exact production ``build_preamble``, ``expand_subkeys``,
``pack_bytes_to_slots``, ``permute_lexicon``, ``payload_positions``, and
carrier ``render()`` pipeline.

NEVER used in production code — strictly for test/benchmark sampling.
"""

from __future__ import annotations

import random

from sebald_carriers import get_carrier
from sebald_core.crypto import (
    BUCKET_IDS_BY_SIZE,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    SALT_BYTES,
    build_preamble,
    expand_subkeys,
    wire_frame_size,
)
from sebald_core.lexicon import load_lexicon, load_lexicon_v2, permute_lexicon
from sebald_core.stego import (
    pack_bytes_to_slots,
    payload_positions,
    preamble_positions,
)
from sebald_core.tokenize import extract_dispatch_body, tokenize
from tests.steganalysis import DispatchSample


def sample_v0x20_dispatch(
    carrier_id: int,
    bucket_size: int,
    *,
    seed: int,
) -> DispatchSample:
    """Sample one deterministic, statistically identical 0x20 dispatch."""
    rng = random.Random(seed)
    bucket_id = BUCKET_IDS_BY_SIZE[bucket_size]

    salt = rng.randbytes(SALT_BYTES)
    root_key = rng.randbytes(32)
    wire_frame = rng.randbytes(wire_frame_size(bucket_size))

    preamble = build_preamble(
        bucket_id=bucket_id,
        carrier_id=carrier_id,
        salt=salt,
        version=PROTOCOL_VERSION_V1,
    )
    keys = expand_subkeys(root_key)

    canonical_words = load_lexicon()
    permuted_words, _ = permute_lexicon(keys.lex_perm_key, canonical_words)

    pre_slots = pack_bytes_to_slots(preamble.raw)
    pre_pos = preamble_positions()
    pay_slots = pack_bytes_to_slots(wire_frame)
    pay_pos = payload_positions(keys.stride_key, len(pay_slots), start_pos=pre_pos[-1])

    slot_map: dict[int, str] = {}
    for pos, slot_idx in zip(pre_pos, pre_slots, strict=True):
        slot_map[pos] = canonical_words[slot_idx]
    for pos, slot_idx in zip(pay_pos, pay_slots, strict=True):
        slot_map[pos] = permuted_words[slot_idx]

    carrier = get_carrier(carrier_id)
    dispatch_text = carrier.render(slot_map, rng=rng, version=PROTOCOL_VERSION_V1)
    tokens = tokenize(extract_dispatch_body(dispatch_text))

    return DispatchSample(
        carrier_id=carrier_id,
        carrier_slug=carrier.info.slug,
        bucket_size=bucket_size,
        dispatch_text=dispatch_text,
        preamble_positions=pre_pos,
        payload_positions=pay_pos,
        total_tokens=len(tokens),
    )


def sample_v0x21_dispatch(
    carrier_id: int,
    bucket_size: int,
    *,
    seed: int,
) -> DispatchSample:
    """Sample one deterministic, statistically identical 0x21 dispatch."""
    rng = random.Random(seed)
    bucket_id = BUCKET_IDS_BY_SIZE[bucket_size]

    salt = rng.randbytes(SALT_BYTES)
    root_key = rng.randbytes(32)
    wire_frame = rng.randbytes(wire_frame_size(bucket_size))

    preamble = build_preamble(
        bucket_id=bucket_id,
        carrier_id=carrier_id,
        salt=salt,
        version=PROTOCOL_VERSION_V2,
    )
    keys = expand_subkeys(root_key)

    canonical_words = load_lexicon_v2()
    permuted_words, _ = permute_lexicon(keys.lex_perm_key, canonical_words)

    pre_slots = pack_bytes_to_slots(preamble.raw)
    pre_pos = preamble_positions()
    pay_slots = pack_bytes_to_slots(wire_frame)
    pay_pos = payload_positions(keys.stride_key, len(pay_slots), start_pos=pre_pos[-1])

    slot_map: dict[int, str] = {}
    for pos, slot_idx in zip(pre_pos, pre_slots, strict=True):
        slot_map[pos] = canonical_words[slot_idx]
    for pos, slot_idx in zip(pay_pos, pay_slots, strict=True):
        slot_map[pos] = permuted_words[slot_idx]

    carrier = get_carrier(carrier_id)
    dispatch_text = carrier.render(slot_map, rng=rng, version=PROTOCOL_VERSION_V2)
    tokens = tokenize(extract_dispatch_body(dispatch_text))

    return DispatchSample(
        carrier_id=carrier_id,
        carrier_slug=carrier.info.slug,
        bucket_size=bucket_size,
        dispatch_text=dispatch_text,
        preamble_positions=pre_pos,
        payload_positions=pay_pos,
        total_tokens=len(tokens),
    )

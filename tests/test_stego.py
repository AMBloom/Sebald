"""End-to-end steganography, packing, stride, and copy-paste fuzz tests."""

from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pytest

import sebald_core.stego as stego_mod
from sebald_core.crypto import (
    CARRIER_CUSTOM_COVER,
    PREAMBLE_BYTES,
    PROTOCOL_VERSION,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    pack_header_flags,
)
from sebald_core.errors import VERIFICATION_FAILED_MESSAGE, ConfigError, SebaldVerificationError
from sebald_core.lexicon import load_lexicon, load_lexicon_v2
from sebald_core.stego import (
    PREAMBLE_SLOTS,
    PREAMBLE_STRIDE,
    STRIDE_MAX,
    STRIDE_MIN,
    capacity_table,
    decode_dispatch,
    encode_dispatch,
    pack_bytes_to_slots,
    preamble_positions,
    sample_stride,
    slots_for_bytes,
    unpack_slots_to_bytes,
)
from sebald_core.tokenize import tokenize


def test_preamble_slot13_bit_packing_explicit() -> None:
    raw = bytes(range(1, PREAMBLE_BYTES + 1))
    slots = pack_bytes_to_slots(raw)
    assert len(slots) == PREAMBLE_SLOTS == 14
    expected_slot13 = ((raw[17] & 0x01) << 10) | (raw[18] << 2) | 0b00
    assert slots[13] == expected_slot13
    assert unpack_slots_to_bytes(slots, PREAMBLE_BYTES) == raw


def test_capacity_table_matches_spec() -> None:
    tiers = {t.name: t for t in capacity_table()}
    assert (tiers["Micro"].wire_bytes, tiers["Micro"].payload_slots, tiers["Micro"].payload_pad_bits, tiers["Micro"].mean_words, tiers["Micro"].worst_case_words) == (62, 46, 10, 360, 498)
    assert (tiers["Standard"].wire_bytes, tiers["Standard"].payload_slots, tiers["Standard"].payload_pad_bits, tiers["Standard"].mean_words, tiers["Standard"].worst_case_words) == (94, 69, 7, 498, 705)
    assert (tiers["Extended"].wire_bytes, tiers["Extended"].payload_slots, tiers["Extended"].payload_pad_bits, tiers["Extended"].mean_words, tiers["Extended"].worst_case_words) == (158, 115, 1, 774, 1119)
    assert (tiers["Maximum"].wire_bytes, tiers["Maximum"].payload_slots, tiers["Maximum"].payload_pad_bits, tiers["Maximum"].mean_words, tiers["Maximum"].worst_case_words) == (286, 208, 0, 1332, 1956)


def test_preamble_positions_locked_to_stride_6() -> None:
    assert PREAMBLE_STRIDE == 6
    assert preamble_positions() == (5, 11, 17, 23, 29, 35, 41, 47, 53, 59, 65, 71, 77, 83)


def test_stride_sampling_range_and_uniformity() -> None:
    counts = Counter(sample_stride(b"\x5a" * 32, i) for i in range(10_000))
    assert set(counts.keys()) == set(range(STRIDE_MIN, STRIDE_MAX + 1))
    # Expected count per value is ~1,428.6; generous chi-free bounds for deterministic key.
    for stride in range(STRIDE_MIN, STRIDE_MAX + 1):
        assert 1250 <= counts[stride] <= 1600


@pytest.mark.parametrize(
    ("plaintext", "expected_bucket"),
    [
        ("", 32),
        ("a", 32),
        ("b" * 32, 32),
        ("c" * 33, 64),
        ("d" * 64, 64),
        ("e" * 65, 128),
        ("f" * 128, 128),
        ("g" * 129, 256),
        ("h" * 256, 256),
        ("caf\u00e9 \u4e2d\u6587 \U0001f511", 32),
        ("\u4e2d" * 85, 256),  # 255 UTF-8 bytes
    ],
)
def test_full_stego_roundtrip_all_buckets_and_utf8(
    fast_kdf: None,
    plaintext: str,
    expected_bucket: int,
) -> None:
    res = encode_dispatch(plaintext, "observatory-ledger-key", rng=random.Random(123))
    assert res.bucket_size == expected_bucket
    decoded = decode_dispatch(res.dispatch_text, "observatory-ledger-key")
    assert decoded.plaintext == plaintext
    assert decoded.bucket_size == expected_bucket


def test_full_stego_real_argon2id_smoke() -> None:
    plaintext = "Meet by the north sundial at dusk."
    passphrase = "paper-weight-obsidian"
    res = encode_dispatch(plaintext, passphrase)
    decoded = decode_dispatch(res.dispatch_text, passphrase)
    assert decoded.plaintext == plaintext


def test_repeated_encodes_produce_distinct_outputs(fast_kdf: None) -> None:
    res1 = encode_dispatch("same message", "same passphrase")
    res2 = encode_dispatch("same message", "same passphrase")
    assert res1.dispatch_text != res2.dispatch_text
    assert res1.payload_positions != res2.payload_positions


def test_decode_empty_passphrase_raises_config_error(fast_kdf: None) -> None:
    res = encode_dispatch("hello", "valid-pass")
    with pytest.raises(ConfigError):
        decode_dispatch(res.dispatch_text, "")


def test_decode_pre_kdf_rejects_bad_preamble_without_calling_kdf() -> None:
    cases = [
        (PROTOCOL_VERSION_V1, pack_header_flags(0, 3, 0, 0), 0x00, load_lexicon()),
        (PROTOCOL_VERSION_V2, pack_header_flags(0, 3, 0, 0), 0x00, load_lexicon_v2()),
        (PROTOCOL_VERSION_V2, 0x00, CARRIER_CUSTOM_COVER, load_lexicon_v2()),
    ]
    for ver, flags, cid, words in cases:
        bad_raw = bytes((ver, flags, cid)) + b"\x00" * 16
        bad_slots = pack_bytes_to_slots(bad_raw)
        tokens = ["ledger"] * 120
        for pos, s_idx in zip(preamble_positions(), bad_slots, strict=True):
            tokens[pos] = words[s_idx]
        crafted_text = " ".join(tokens)

        with patch.object(stego_mod, "derive_root_key") as kdf_spy:
            with pytest.raises(SebaldVerificationError) as exc_info:
                decode_dispatch(crafted_text, "any-pass")
            assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE
            kdf_spy.assert_not_called()


def test_backward_compat_decode_v1_interop_vectors() -> None:
    vectors_path = Path(__file__).resolve().parent / "vectors" / "v1_interop.json"
    data = json.loads(vectors_path.read_text(encoding="utf-8"))
    roundtrips = data["roundtrip_vectors"]
    assert len(roundtrips) == 8
    for vec in roundtrips:
        decoded = decode_dispatch(vec["dispatch_text"], vec["passphrase"])
        assert decoded.plaintext == vec["plaintext"]
        assert decoded.preamble.version == PROTOCOL_VERSION_V1
        assert decoded.preamble.carrier_id == vec["carrier_id"]
        assert decoded.bucket_size == vec["bucket_size"]


def test_nonzero_preamble_pad_bits_rejected() -> None:
    raw = bytes((PROTOCOL_VERSION, 0x00, 0x00)) + b"\x00" * 16
    slots = pack_bytes_to_slots(raw)
    # Flip LSB (pad bit) of final preamble slot.
    slots[-1] ^= 0x01
    with pytest.raises(SebaldVerificationError) as exc_info:
        unpack_slots_to_bytes(slots, PREAMBLE_BYTES)
    assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE


@pytest.mark.parametrize("wire_len", [62, 94, 158])
def test_nonzero_payload_pad_bits_rejected(wire_len: int) -> None:
    _, pad_bits = slots_for_bytes(wire_len)
    assert pad_bits > 0
    slots = pack_bytes_to_slots(b"\xab" * wire_len)
    slots[-1] ^= 1
    with pytest.raises(SebaldVerificationError) as exc_info:
        unpack_slots_to_bytes(slots, wire_len)
    assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE


def test_truncation_and_non_lexicon_token_and_wrong_pass(fast_kdf: None) -> None:
    res = encode_dispatch("verify truncation", "amber-lamp")

    # Wrong passphrase
    with pytest.raises(SebaldVerificationError) as e1:
        decode_dispatch(res.dispatch_text, "wrong-lamp")
    assert str(e1.value) == VERIFICATION_FAILED_MESSAGE

    # Truncated preamble
    toks = tokenize(res.dispatch_text)
    with pytest.raises(SebaldVerificationError) as e2:
        decode_dispatch(" ".join(toks[:50]), "amber-lamp")
    assert str(e2.value) == VERIFICATION_FAILED_MESSAGE

    # Truncated payload
    with pytest.raises(SebaldVerificationError) as e3:
        decode_dispatch(" ".join(toks[:-12]), "amber-lamp")
    assert str(e3.value) == VERIFICATION_FAILED_MESSAGE

    # Non-lexicon word inserted at preamble slot 0 (index 5)
    mutated = list(toks)
    mutated[5] = "zzzznonexistent"
    with pytest.raises(SebaldVerificationError) as e4:
        decode_dispatch(" ".join(mutated), "amber-lamp")
    assert str(e4.value) == VERIFICATION_FAILED_MESSAGE


def test_copypaste_fuzz_resilience(fast_kdf: None) -> None:
    plaintext = "Copy-paste resilience verified: 100%."
    passphrase = "quiet-archive-desk"
    res = encode_dispatch(plaintext, passphrase, rng=random.Random(7))
    words = res.dispatch_text.split()

    # 1. CRLF + double spaces + tabs
    crlf_text = "\r\n  ".join(words)
    assert decode_dispatch(crlf_text, passphrase).plaintext == plaintext

    # 2. ALL-CAPS + Title Case
    assert decode_dispatch(res.dispatch_text.upper(), passphrase).plaintext == plaintext
    assert decode_dispatch(res.dispatch_text.title(), passphrase).plaintext == plaintext

    # 3. Smart quotes, em-dashes, trailing commas/periods on codeword slots
    slot_set = set(res.preamble_positions) | set(res.payload_positions)
    decorated = []
    for idx, w in enumerate(words):
        if idx in slot_set:
            w = f"\u201c{w.upper()},\u201d\u2014"
        decorated.append(w)
    fuzz_text = "\t".join(decorated).replace("\t", "\r\n   ")
    assert decode_dispatch(fuzz_text, passphrase).plaintext == plaintext

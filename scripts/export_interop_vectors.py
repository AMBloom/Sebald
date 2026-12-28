"""Export deterministic Python v1.0.0 golden interop vectors for Sprint 5.

Generates ``tests/vectors/v1_interop.json`` using existing ``sebald_core``,
``sebald_carriers``, and ``sebald_web.app.compute_highlight_spans`` primitives
without modifying ``src/``. Every positive dispatch is self-verified with
unmodified ``sebald_core.stego.decode_dispatch()``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import struct
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from sebald_carriers import get_carrier
from sebald_core.crypto import (
    CARRIER_CORRESPONDENCE,
    CARRIER_CULINARY,
    CARRIER_CUSTOM_COVER,
    CARRIER_FIELD_LOG,
    CARRIER_MANIFEST,
    CARRIER_NEUTRAL_PROSE,
    CARRIER_PLAYBILL,
    PREAMBLE_BYTES,
    PROTOCOL_VERSION,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    build_preamble,
    derive_root_key,
    expand_subkeys,
    pack_header_flags,
    select_bucket,
    unpack_header_flags,
)
from sebald_core.errors import SebaldVerificationError
from sebald_core.lexicon import (
    LEXICON_V1_SHA256,
    LEXICON_V2_SHA256,
    load_lexicon,
    load_lexicon_v2,
    permute_lexicon,
)
from sebald_core.stego import (
    decode_dispatch,
    pack_bytes_to_slots,
    payload_positions,
    preamble_positions,
    sample_stride,
)
from sebald_core.tokenize import (
    BODY_END_MARKER,
    BODY_START_MARKER,
    extract_dispatch_body,
    tokenize,
    tokenize_with_spans,
)
from sebald_web.app import compute_highlight_spans

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = REPO_ROOT / "tests" / "vectors" / "v1_interop.json"
V2_OUTPUT_PATH = REPO_ROOT / "tests" / "vectors" / "v2_interop.json"


def _deterministic_salt(tag: int) -> bytes:
    return hashlib.sha256(f"sebald-v1-interop-salt-{tag}".encode("ascii")).digest()[:16]


def _deterministic_nonce(tag: int) -> bytes:
    return hashlib.sha256(f"sebald-v1-interop-nonce-{tag}".encode("ascii")).digest()[:12]


def _deterministic_salt_v2(tag: int) -> bytes:
    return hashlib.sha256(f"sebald-v2-interop-salt-{tag}".encode("ascii")).digest()[:16]


def _deterministic_nonce_v2(tag: int) -> bytes:
    return hashlib.sha256(f"sebald-v2-interop-nonce-{tag}".encode("ascii")).digest()[:12]


def _encode_deterministic(
    plaintext: str,
    passphrase: str,
    *,
    carrier_id: int,
    salt: bytes,
    nonce: bytes,
    seed: int,
    bucket_override: int | None = None,
    cover_text: str | None = None,
) -> dict[str, Any]:
    encoded = plaintext.encode("utf-8")
    bucket_id, bucket_size = select_bucket(len(encoded), bucket_override=bucket_override)
    preamble = build_preamble(bucket_id=bucket_id, carrier_id=carrier_id, salt=salt)
    root_key = derive_root_key(passphrase, preamble.salt, preamble.kdf_profile)
    keys = expand_subkeys(root_key)

    inner = (
        struct.pack(">H", len(encoded))
        + encoded
        + (b"\x00" * (bucket_size - len(encoded)))
    )
    ct_and_tag = AESGCM(keys.enc_key).encrypt(nonce, inner, preamble.raw)
    wire_frame = nonce + ct_and_tag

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
    dispatch_text = carrier.render(slot_map, cover_text=cover_text, rng=random.Random(seed))

    # Self-verify using unmodified Python v1.0.0 decode_dispatch().
    decoded = decode_dispatch(dispatch_text, passphrase)
    assert decoded.plaintext == plaintext
    assert decoded.preamble.carrier_id == carrier_id
    assert decoded.bucket_size == bucket_size

    body_only_text: str | None = None
    if carrier_id in (
        CARRIER_CORRESPONDENCE,
        CARRIER_FIELD_LOG,
        CARRIER_PLAYBILL,
        CARRIER_CULINARY,
        CARRIER_MANIFEST,
    ):
        body_only_text = extract_dispatch_body(dispatch_text)
        body_decoded = decode_dispatch(body_only_text, passphrase)
        assert body_decoded.plaintext == plaintext
        assert body_decoded.preamble.carrier_id == carrier_id
        assert body_decoded.bucket_size == bucket_size

    highlights = compute_highlight_spans(dispatch_text, pre_pos, pay_pos)
    return {
        "passphrase": passphrase,
        "plaintext": plaintext,
        "carrier_id": carrier_id,
        "bucket_size": bucket_size,
        "dispatch_text": dispatch_text,
        "body_only_text": body_only_text,
        "preamble_positions": list(pre_pos),
        "payload_positions": list(pay_pos),
        "highlight_spans": highlights,
    }


def _replace_preamble_in_text(dispatch_text: str, raw_preamble: bytes) -> str:
    """Replace the 14 preamble slot tokens in an unframed dispatch text."""
    assert len(raw_preamble) == PREAMBLE_BYTES
    canonical_words = load_lexicon()
    pre_slots = pack_bytes_to_slots(raw_preamble)
    pre_pos = preamble_positions()
    return _replace_tokens_at_positions(
        dispatch_text,
        {pos: canonical_words[slot] for pos, slot in zip(pre_pos, pre_slots, strict=True)},
    )


def _replace_tokens_at_positions(text: str, replacements: dict[int, str]) -> str:
    """Replace exact token indices in an unframed dispatch text."""
    words = text.split()
    for pos, word in replacements.items():
        words[pos] = word
    return " ".join(words)


def _build_custom_cover_text(word_count: int = 560) -> str:
    base_sentences = [
        '🔒 "Archive" clerk noted the ledger remained quiet beside the east window.',
        "BRASS lanterns burned steadily along the north gallery throughout dusk.",
        "Observers sketched coastal tides inside unbleached linen notebooks.",
        "Duplicate receipts awaited formal stamping near the oak cabinet.",
        "Cool harbor air drifted past the courtyard transom until midnight.",
        "Caretakers swept the granite steps and checked every iron latch.",
        "Survey charts rested flat beneath heavy glass paperweights.",
        "Spare pencils, twine, and gummed labels filled the utility drawer.",
        "Rainwater tapped softly against the skylight while parcels were sorted.",
        "Wooden drawers swelled slightly during damp November evenings.",
    ]
    out: list[str] = []
    idx = 0
    while len(tokenize(" ".join(out))) < word_count:
        out.append(base_sentences[idx % len(base_sentences)])
        idx += 1
    return "\n\n".join(out)


def _assert_verification_fails(text: str, passphrase: str) -> None:
    try:
        decode_dispatch(text, passphrase)
    except SebaldVerificationError as exc:
        assert str(exc) == "Verification failed."
        return
    raise AssertionError("Expected SebaldVerificationError for negative vector.")


def main() -> None:
    canonical_words = load_lexicon()

    # 1. Preamble pack/unpack vectors
    preamble_vectors: list[dict[str, Any]] = []
    for idx, (bucket_id, carrier_id) in enumerate(
        (
            (0, CARRIER_NEUTRAL_PROSE),
            (1, CARRIER_CORRESPONDENCE),
            (2, CARRIER_PLAYBILL),
            (3, CARRIER_CUSTOM_COVER),
        )
    ):
        salt = _deterministic_salt(10 + idx)
        pre = build_preamble(bucket_id=bucket_id, carrier_id=carrier_id, salt=salt)
        mode, kdf_profile, reserved, unpacked_bid = unpack_header_flags(pre.raw[1])
        preamble_vectors.append(
            {
                "raw_hex": pre.raw.hex(),
                "version": pre.version,
                "mode": mode,
                "kdf_profile": kdf_profile,
                "reserved": reserved,
                "bucket_id": unpacked_bid,
                "bucket_size": pre.bucket_size,
                "carrier_id": pre.carrier_id,
                "salt_hex": salt.hex(),
                "slots": pack_bytes_to_slots(pre.raw),
            }
        )

    # 2. Real RFC 9106 Profile 0 Argon2id + HKDF-SHA256 vector
    kdf_passphrase = "north-observatory-ledger-1954"
    kdf_salt = _deterministic_salt(0)
    root_key = derive_root_key(kdf_passphrase, kdf_salt, 0)
    subkeys = expand_subkeys(root_key)
    kdf_vector = {
        "passphrase": kdf_passphrase,
        "salt_hex": kdf_salt.hex(),
        "root_key_hex": root_key.hex(),
        "enc_key_hex": subkeys.enc_key.hex(),
        "stride_key_hex": subkeys.stride_key.hex(),
        "lex_perm_key_hex": subkeys.lex_perm_key.hex(),
    }

    # 3. Lexicon Fisher-Yates permutation & stride vectors
    permuted_words, _ = permute_lexicon(subkeys.lex_perm_key, canonical_words)
    permuted_sha256 = hashlib.sha256("\n".join(permuted_words).encode("ascii")).hexdigest()
    strides = [sample_stride(subkeys.stride_key, i) for i in range(208)]
    pay_pos_208 = list(payload_positions(subkeys.stride_key, 208))
    lexicon_and_stride = {
        "permuted_sha256": permuted_sha256,
        "permuted_head": list(permuted_words[:32]),
        "permuted_mid": list(permuted_words[1008:1040]),
        "permuted_tail": list(permuted_words[2016:2048]),
        "strides": strides,
        "payload_positions_208": pay_pos_208,
    }

    # 4. Canonical tokenizer & code-point span vectors
    tok_inputs: list[tuple[str, str]] = [
        ("nfkc_ligatures", "ﬁle ﬂoor ﬃce"),
        ("combining_marks", "cafe\u0301 re\u0301sume\u0301"),
        ("invisible_chars", "a\u00adb c\u200bd e\u200cf g\u200dh \ufeffink"),
        ("smart_quotes", "“archive” ‘clerk’ ’tis"),
        ("dashes", "archival—notes north–south a--b"),
        ("contractions", "don't clerk's we'll"),
        ("accented_letters", "naïve résumé façade"),
        ("astral_emoji", '🔒 "Ledger" 🗝️ — filed!'),
        ("punctuation_wrapping", "(quiet), [ledger]; «folio»."),
    ]
    tokenizer_vectors = [
        {
            "name": name,
            "input": text,
            "expected_tokens": tokenize(text),
            "expected_spans": [
                {"token": s.token, "start": s.start, "end": s.end}
                for s in tokenize_with_spans(text)
            ],
        }
        for name, text in tok_inputs
    ]

    boundary_vectors = [
        {
            "name": "valid_framed",
            "input": f"HEADER LINE\n\n{BODY_START_MARKER}\nQuiet ledger notes.\n{BODY_END_MARKER}\n\nFOOTER",
            "expected_body": "Quiet ledger notes.",
        },
        {
            "name": "unframed",
            "input": "Plain unframed archival prose.",
            "expected_body": "Plain unframed archival prose.",
        },
        {
            "name": "em_dash_markers",
            "input": "Header\n—— BEGIN DISPATCH BODY ——\nBody text.\n—— END DISPATCH BODY ——\nFooter",
            "expected_body": "Body text.",
        },
    ]

    # 5. Full encode/decode round-trip vectors (real RFC 9106 Argon2id)
    custom_cover = _build_custom_cover_text(560)
    multibyte_64 = "Archival note: naïve café — 記録 🔒"
    assert 32 < len(multibyte_64.encode("utf-8")) <= 64
    exact_128 = "Observatory dispatch ledger note: " + ("x" * (128 - len("Observatory dispatch ledger note: ")))
    assert len(exact_128.encode("utf-8")) == 128
    exact_256 = "V.F.D. archival wire record: " + ("a" * (256 - len("V.F.D. archival wire record: ")))
    assert len(exact_256.encode("utf-8")) == 256

    roundtrip_specs: list[tuple[str, str, str, int, int, int | None, str | None]] = [
        ("neutral_32_empty", "", "empty-passphrase-test", CARRIER_NEUTRAL_PROSE, 100, None, None),
        ("neutral_32_ascii", "Meet at desk four.", kdf_passphrase, CARRIER_NEUTRAL_PROSE, 101, None, None),
        ("correspondence_64_utf8", multibyte_64, "corr-key-1958", CARRIER_CORRESPONDENCE, 102, None, None),
        ("field_log_32", "Barometer falling steadily.", "field-key-1959", CARRIER_FIELD_LOG, 103, None, None),
        ("playbill_128", exact_128, "playbill-key-1960", CARRIER_PLAYBILL, 104, None, None),
        ("culinary_32", "Steep rosemary gently.", "culinary-key-1961", CARRIER_CULINARY, 105, None, None),
        ("manifest_256", exact_256, "manifest-key-1962", CARRIER_MANIFEST, 106, None, None),
        ("custom_32_emoji", "Ledger key intact.", "custom-key-1963", CARRIER_CUSTOM_COVER, 107, None, custom_cover),
    ]

    roundtrip_vectors: list[dict[str, Any]] = []
    for idx, (name, pt, pw, cid, seed, b_override, cover) in enumerate(roundtrip_specs):
        vec = _encode_deterministic(
            pt,
            pw,
            carrier_id=cid,
            salt=_deterministic_salt(200 + idx),
            nonce=_deterministic_nonce(200 + idx),
            seed=seed,
            bucket_override=b_override,
            cover_text=cover,
        )
        vec["name"] = name
        roundtrip_vectors.append(vec)

    # 6. Negative vectors
    good_salt = _deterministic_salt(300)
    good_flags = pack_header_flags(mode=0, kdf_profile=0, bucket_id=0, reserved=0)
    invalid_preambles: list[dict[str, str]] = [
        {"name": "invalid_version", "raw_hex": (bytes((0x21, good_flags, 0x00)) + good_salt).hex()},
        {
            "name": "mode_1_reserved",
            "raw_hex": (bytes((0x20, pack_header_flags(1, 0, 0, 0), 0x00)) + good_salt).hex(),
        },
        {
            "name": "kdf_profile_1",
            "raw_hex": (bytes((0x20, pack_header_flags(0, 1, 0, 0), 0x00)) + good_salt).hex(),
        },
        {
            "name": "kdf_profile_7",
            "raw_hex": (bytes((0x20, pack_header_flags(0, 7, 0, 0), 0x00)) + good_salt).hex(),
        },
        {
            "name": "reserved_1",
            "raw_hex": (bytes((0x20, pack_header_flags(0, 0, 0, 1), 0x00)) + good_salt).hex(),
        },
        {
            "name": "reserved_3",
            "raw_hex": (bytes((0x20, pack_header_flags(0, 0, 0, 3), 0x00)) + good_salt).hex(),
        },
        {"name": "unknown_carrier_0x99", "raw_hex": (bytes((0x20, good_flags, 0x99)) + good_salt).hex()},
        {"name": "wrong_length_18b", "raw_hex": (bytes((0x20, good_flags, 0x00)) + good_salt[:15]).hex()},
    ]

    valid_pre_raw = bytes((0x20, good_flags, 0x00)) + good_salt
    bad_pre_slots = pack_bytes_to_slots(valid_pre_raw)
    bad_pre_slots[-1] |= 0b01  # non-zero trailing pad bit
    bad_pay_slots = pack_bytes_to_slots(b"\x11" * 62)
    bad_pay_slots[-1] |= 0b01  # non-zero trailing pad bit (10 pad bits for 62B)

    base_neutral = next(v for v in roundtrip_vectors if v["name"] == "neutral_32_ascii")
    base_text = base_neutral["dispatch_text"]
    base_pw = base_neutral["passphrase"]
    base_pre_raw = bytes(
        (0x20, good_flags, CARRIER_NEUTRAL_PROSE)
    ) + _deterministic_salt(201)

    def _tampered_preamble_dispatch(ver: int, flags: int, cid: int) -> str:
        raw = bytes((ver, flags, cid)) + _deterministic_salt(201)
        return _replace_preamble_in_text(base_text, raw)

    # Non-zero trailing pad bits on preamble slot 13 (index 83)
    bad_pad_pre_slots = pack_bytes_to_slots(base_pre_raw)
    bad_pad_pre_slots[-1] |= 0b10
    bad_pad_dispatch = _replace_tokens_at_positions(
        base_text,
        {
            pos: canonical_words[slot]
            for pos, slot in zip(preamble_positions(), bad_pad_pre_slots, strict=True)
        },
    )

    # Non-lexicon token at preamble slot
    non_lexicon_dispatch = _replace_tokens_at_positions(base_text, {5: "notalexiconwordxyz"})

    # Truncated dispatch (< 84 tokens)
    truncated_dispatch = " ".join(base_text.split()[:50])

    # Tampered carrier_id (0x00 -> 0x01, valid allowlisted carrier -> fails AAD post-KDF)
    tampered_carrier_dispatch = _tampered_preamble_dispatch(0x20, good_flags, CARRIER_CORRESPONDENCE)

    invalid_dispatches = [
        {
            "name": "invalid_version",
            "dispatch_text": _tampered_preamble_dispatch(0x21, good_flags, 0x00),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "mode_1",
            "dispatch_text": _tampered_preamble_dispatch(0x20, pack_header_flags(1, 0, 0, 0), 0x00),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "kdf_profile_1",
            "dispatch_text": _tampered_preamble_dispatch(0x20, pack_header_flags(0, 1, 0, 0), 0x00),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "reserved_nonzero",
            "dispatch_text": _tampered_preamble_dispatch(0x20, pack_header_flags(0, 0, 0, 2), 0x00),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "unknown_carrier_0x99",
            "dispatch_text": _tampered_preamble_dispatch(0x20, good_flags, 0x99),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "nonzero_preamble_pad_bits",
            "dispatch_text": bad_pad_dispatch,
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "truncated_slots",
            "dispatch_text": truncated_dispatch,
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "non_lexicon_token",
            "dispatch_text": non_lexicon_dispatch,
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "marker_missing_end",
            "dispatch_text": f"Header\n{BODY_START_MARKER}\n{base_text}",
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "marker_missing_start",
            "dispatch_text": f"{base_text}\n{BODY_END_MARKER}\nFooter",
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "marker_reversed",
            "dispatch_text": f"{BODY_END_MARKER}\n{base_text}\n{BODY_START_MARKER}",
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "marker_duplicate_start",
            "dispatch_text": f"{BODY_START_MARKER}\n{BODY_START_MARKER}\n{base_text}\n{BODY_END_MARKER}",
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "tampered_carrier_id_aad",
            "dispatch_text": tampered_carrier_dispatch,
            "passphrase": base_pw,
            "expect_kdf_called": True,
        },
        {
            "name": "wrong_passphrase",
            "dispatch_text": base_text,
            "passphrase": "incorrect-passphrase-value",
            "expect_kdf_called": True,
        },
    ]

    for neg in invalid_dispatches:
        _assert_verification_fails(neg["dispatch_text"], neg["passphrase"])

    payload = {
        "meta": {
            "version": "1.0.0",
            "protocol_version": PROTOCOL_VERSION_V1,
            "lexicon_v1_sha256": LEXICON_V1_SHA256,
        },
        "preamble_vectors": preamble_vectors,
        "kdf_vector": kdf_vector,
        "lexicon_and_stride": lexicon_and_stride,
        "tokenizer_vectors": tokenizer_vectors,
        "boundary_vectors": boundary_vectors,
        "roundtrip_vectors": roundtrip_vectors,
        "negative_vectors": {
            "invalid_preambles": invalid_preambles,
            "invalid_slot_pad_bits": {
                "preamble_slots": bad_pre_slots,
                "payload_32b_slots": bad_pay_slots,
            },
            "invalid_dispatches": invalid_dispatches,
        },
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_PATH} ({OUTPUT_PATH.stat().st_size} bytes)")


def _encode_deterministic_v2(
    plaintext: str,
    passphrase: str,
    *,
    carrier_id: int,
    version: int,
    salt: bytes,
    nonce: bytes,
    seed: int,
    bucket_override: int | None = None,
    cover_text: str | None = None,
) -> dict[str, Any]:
    encoded = plaintext.encode("utf-8")
    bucket_id, bucket_size = select_bucket(len(encoded), bucket_override=bucket_override)
    preamble = build_preamble(
        bucket_id=bucket_id,
        carrier_id=carrier_id,
        salt=salt,
        version=version,
    )
    root_key = derive_root_key(passphrase, preamble.salt, preamble.kdf_profile)
    keys = expand_subkeys(root_key)

    inner = (
        struct.pack(">H", len(encoded))
        + encoded
        + (b"\x00" * (bucket_size - len(encoded)))
    )
    ct_and_tag = AESGCM(keys.enc_key).encrypt(nonce, inner, preamble.raw)
    wire_frame = nonce + ct_and_tag

    is_v2 = preamble.version == PROTOCOL_VERSION_V2
    canonical_words = load_lexicon_v2() if is_v2 else load_lexicon()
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
    dispatch_text = carrier.render(
        slot_map,
        cover_text=cover_text,
        rng=random.Random(seed),
        version=preamble.version,
    )

    decoded = decode_dispatch(dispatch_text, passphrase)
    assert decoded.plaintext == plaintext
    assert decoded.preamble.carrier_id == carrier_id
    assert decoded.preamble.version == preamble.version
    assert decoded.bucket_size == bucket_size

    body_only_text: str | None = None
    if carrier_id in (
        CARRIER_CORRESPONDENCE,
        CARRIER_FIELD_LOG,
        CARRIER_PLAYBILL,
        CARRIER_CULINARY,
        CARRIER_MANIFEST,
    ):
        body_only_text = extract_dispatch_body(dispatch_text)
        body_decoded = decode_dispatch(body_only_text, passphrase)
        assert body_decoded.plaintext == plaintext
        assert body_decoded.preamble.carrier_id == carrier_id
        assert body_decoded.preamble.version == preamble.version
        assert body_decoded.bucket_size == bucket_size

    highlights = compute_highlight_spans(dispatch_text, pre_pos, pay_pos)
    return {
        "passphrase": passphrase,
        "plaintext": plaintext,
        "version": preamble.version,
        "carrier_id": carrier_id,
        "bucket_size": bucket_size,
        "dispatch_text": dispatch_text,
        "body_only_text": body_only_text,
        "preamble_positions": list(pre_pos),
        "payload_positions": list(pay_pos),
        "highlight_spans": highlights,
    }


def _replace_preamble_v2(dispatch_text: str, raw_preamble: bytes) -> str:
    """Replace the 14 preamble slot tokens using ``lexicon_v2_nouns``."""
    assert len(raw_preamble) == PREAMBLE_BYTES
    canonical_words = load_lexicon_v2()
    pre_slots = pack_bytes_to_slots(raw_preamble)
    pre_pos = preamble_positions()
    return _replace_tokens_at_positions(
        dispatch_text,
        {pos: canonical_words[slot] for pos, slot in zip(pre_pos, pre_slots, strict=True)},
    )


def export_v2_vectors() -> None:
    """Export deterministic 0x21 golden interop vectors (plus 0xFE on 0x20)."""
    canonical_v2 = load_lexicon_v2()

    # Reuse the RFC 9106 KDF vector parameters to verify lexicon_v2 permutation parity.
    kdf_passphrase = "north-observatory-ledger-1954"
    kdf_salt = _deterministic_salt(0)
    root_key = derive_root_key(kdf_passphrase, kdf_salt, 0)
    subkeys = expand_subkeys(root_key)
    permuted_v2, _ = permute_lexicon(subkeys.lex_perm_key, canonical_v2)
    permuted_v2_sha256 = hashlib.sha256("\n".join(permuted_v2).encode("ascii")).hexdigest()

    lexicon_v2_permutation = {
        "lex_perm_key_hex": subkeys.lex_perm_key.hex(),
        "permuted_sha256": permuted_v2_sha256,
        "permuted_head": list(permuted_v2[:32]),
        "permuted_mid": list(permuted_v2[1008:1040]),
        "permuted_tail": list(permuted_v2[2016:2048]),
    }

    # All 4 buckets × 6 built-in carriers on 0x21 (24 vectors) with unique salt & nonce.
    builtin_carriers = (
        ("neutral", CARRIER_NEUTRAL_PROSE),
        ("correspondence", CARRIER_CORRESPONDENCE),
        ("field_log", CARRIER_FIELD_LOG),
        ("playbill", CARRIER_PLAYBILL),
        ("culinary", CARRIER_CULINARY),
        ("manifest", CARRIER_MANIFEST),
    )
    bucket_samples: tuple[tuple[int, str], ...] = (
        (32, "Desk note: seal verified."),
        (64, "Archival note: naïve café — 記録 🔒"),
        (
            128,
            "Observatory ledger entry: "
            + ("x" * (128 - len("Observatory ledger entry: "))),
        ),
        (
            256,
            "V.F.D. archival wire record: "
            + ("a" * (256 - len("V.F.D. archival wire record: "))),
        ),
    )
    for b_size, pt in bucket_samples:
        pt_len = len(pt.encode("utf-8"))
        assert pt_len <= b_size
        if b_size == 64:
            assert pt_len > 32

    roundtrip_vectors: list[dict[str, Any]] = []
    idx = 0
    for b_size, pt in bucket_samples:
        for slug, cid in builtin_carriers:
            vec = _encode_deterministic_v2(
                pt,
                f"v2-{slug}-{b_size}-key-{1950 + idx}",
                carrier_id=cid,
                version=PROTOCOL_VERSION_V2,
                salt=_deterministic_salt_v2(100 + idx),
                nonce=_deterministic_nonce_v2(100 + idx),
                seed=500 + idx,
                bucket_override=b_size,
            )
            vec["name"] = f"{slug}_{b_size}_v2"
            roundtrip_vectors.append(vec)
            idx += 1

    # Plus 0xFE on 0x20 confirming dual-version fallback routing.
    custom_cover = _build_custom_cover_text(560)
    custom_vec = _encode_deterministic_v2(
        "Custom cover v0x20 fallback intact.",
        "v2-custom-0x20-fallback-key",
        carrier_id=CARRIER_CUSTOM_COVER,
        version=PROTOCOL_VERSION_V1,
        salt=_deterministic_salt_v2(900),
        nonce=_deterministic_nonce_v2(900),
        seed=900,
        bucket_override=64,
        cover_text=custom_cover,
    )
    custom_vec["name"] = "custom_64_v1_fallback"
    roundtrip_vectors.append(custom_vec)

    # Negative vectors for 0x21 / dual-version validation
    good_salt = _deterministic_salt_v2(300)
    good_flags = pack_header_flags(mode=0, kdf_profile=0, bucket_id=0, reserved=0)
    invalid_preambles: list[dict[str, str]] = [
        {"name": "unknown_version_0x22", "raw_hex": (bytes((0x22, good_flags, 0x00)) + good_salt).hex()},
        {
            "name": "forbidden_v2_custom_cover",
            "raw_hex": (bytes((PROTOCOL_VERSION_V2, good_flags, CARRIER_CUSTOM_COVER)) + good_salt).hex(),
        },
        {
            "name": "mode_1_reserved",
            "raw_hex": (bytes((PROTOCOL_VERSION_V2, pack_header_flags(1, 0, 0, 0), 0x00)) + good_salt).hex(),
        },
        {
            "name": "kdf_profile_1",
            "raw_hex": (bytes((PROTOCOL_VERSION_V2, pack_header_flags(0, 1, 0, 0), 0x00)) + good_salt).hex(),
        },
        {
            "name": "reserved_1",
            "raw_hex": (bytes((PROTOCOL_VERSION_V2, pack_header_flags(0, 0, 0, 1), 0x00)) + good_salt).hex(),
        },
        {
            "name": "unknown_carrier_0x99",
            "raw_hex": (bytes((PROTOCOL_VERSION_V2, good_flags, 0x99)) + good_salt).hex(),
        },
    ]

    base_v2 = next(v for v in roundtrip_vectors if v["name"] == "neutral_32_v2")
    base_text = base_v2["dispatch_text"]
    base_pw = base_v2["passphrase"]
    base_salt = _deterministic_salt_v2(100)
    base_pre_raw = bytes((PROTOCOL_VERSION_V2, good_flags, CARRIER_NEUTRAL_PROSE)) + base_salt

    bad_pad_slots = pack_bytes_to_slots(base_pre_raw)
    bad_pad_slots[-1] |= 0b01
    bad_pad_dispatch = _replace_tokens_at_positions(
        base_text,
        {
            pos: canonical_v2[slot]
            for pos, slot in zip(preamble_positions(), bad_pad_slots, strict=True)
        },
    )

    invalid_dispatches = [
        {
            "name": "forbidden_v2_custom_cover",
            "dispatch_text": _replace_preamble_v2(
                base_text,
                bytes((PROTOCOL_VERSION_V2, good_flags, CARRIER_CUSTOM_COVER)) + base_salt,
            ),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "unknown_version_0x22",
            "dispatch_text": _replace_preamble_v2(
                base_text,
                bytes((0x22, good_flags, CARRIER_NEUTRAL_PROSE)) + base_salt,
            ),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "nonzero_v2_preamble_pad_bits",
            "dispatch_text": bad_pad_dispatch,
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "truncated_v2_slots",
            "dispatch_text": " ".join(base_text.split()[:50]),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "non_lexicon_v2_token_slot_5",
            "dispatch_text": _replace_tokens_at_positions(base_text, {5: "notalexiconwordxyz"}),
            "passphrase": base_pw,
            "expect_kdf_called": False,
        },
        {
            "name": "wrong_passphrase_v2",
            "dispatch_text": base_text,
            "passphrase": "incorrect-v2-passphrase-value",
            "expect_kdf_called": True,
        },
    ]

    for neg in invalid_dispatches:
        _assert_verification_fails(neg["dispatch_text"], neg["passphrase"])

    payload = {
        "meta": {
            "version": "1.2-beta",
            "protocol_version": PROTOCOL_VERSION_V2,
            "lexicon_v1_sha256": LEXICON_V1_SHA256,
            "lexicon_v2_sha256": LEXICON_V2_SHA256,
        },
        "lexicon_v2_permutation": lexicon_v2_permutation,
        "roundtrip_vectors": roundtrip_vectors,
        "negative_vectors": {
            "invalid_preambles": invalid_preambles,
            "invalid_dispatches": invalid_dispatches,
        },
    }

    V2_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    V2_OUTPUT_PATH.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {V2_OUTPUT_PATH} ({V2_OUTPUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export Sebald 2.0 golden interop vectors.")
    parser.add_argument(
        "--v2",
        action="store_true",
        help="Export tests/vectors/v2_interop.json without modifying v1_interop.json.",
    )
    args = parser.parse_args()
    if args.v2:
        export_v2_vectors()
    else:
        main()

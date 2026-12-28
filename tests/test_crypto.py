"""Adversarial and contract tests for sebald_core.crypto."""

from __future__ import annotations

import struct
from unittest.mock import patch

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import sebald_core.crypto as crypto_mod
from sebald_core.crypto import (
    ARGON2ID_ITERATIONS,
    ARGON2ID_LANES,
    ARGON2ID_MEMORY_COST_KIB,
    CARRIER_CUSTOM_COVER,
    CARRIER_NEUTRAL_PROSE,
    NONCE_BYTES,
    PREAMBLE_BYTES,
    PROTOCOL_VERSION,
    PROTOCOL_VERSION_V1,
    PROTOCOL_VERSION_V2,
    SALT_BYTES,
    build_preamble,
    decrypt_frame,
    derive_root_key,
    encrypt_envelope,
    expand_subkeys,
    pack_header_flags,
    parse_and_validate_preamble,
    select_bucket,
    unpack_header_flags,
    wire_frame_size,
)
from sebald_core.errors import (
    VERIFICATION_FAILED_MESSAGE,
    BudgetError,
    ConfigError,
    SebaldVerificationError,
)


def test_real_rfc9106_argon2id_constants_and_roundtrip() -> None:
    assert ARGON2ID_ITERATIONS == 3
    assert ARGON2ID_MEMORY_COST_KIB == 65536
    assert ARGON2ID_LANES == 4

    plaintext = "Archival check: RFC 9106 baseline verified."
    passphrase = "correct-horse-obsidian-ledger"
    env = encrypt_envelope(plaintext, passphrase)
    assert len(env.preamble.raw) == PREAMBLE_BYTES
    assert len(env.wire_frame) == wire_frame_size(64)

    decoded = decrypt_frame(env.preamble, env.wire_frame, env.keys.enc_key)
    assert decoded.plaintext == plaintext
    assert decoded.bucket_size == 64


def test_header_flags_pack_unpack_roundtrip() -> None:
    for mode in (0, 1):
        for kdf_profile in range(8):
            for reserved in range(4):
                for bucket_id in range(4):
                    packed = pack_header_flags(mode, kdf_profile, bucket_id, reserved=reserved)
                    assert 0 <= packed <= 0xFF
                    assert unpack_header_flags(packed) == (mode, kdf_profile, reserved, bucket_id)


@pytest.mark.parametrize(
    ("byte_len", "override", "expected_id", "expected_size"),
    [
        (0, None, 0, 32),
        (1, None, 0, 32),
        (32, None, 0, 32),
        (33, None, 1, 64),
        (64, None, 1, 64),
        (65, None, 2, 128),
        (128, None, 2, 128),
        (129, None, 3, 256),
        (256, None, 3, 256),
        (5, 64, 1, 64),
        (5, 256, 3, 256),
    ],
)
def test_select_bucket(
    byte_len: int,
    override: int | None,
    expected_id: int,
    expected_size: int,
) -> None:
    assert select_bucket(byte_len, override) == (expected_id, expected_size)


def test_budget_errors_over_256_and_invalid_overrides(fast_kdf: None) -> None:
    with pytest.raises(BudgetError):
        encrypt_envelope("x" * 257, "ledger-pass")

    # 86 * 3-byte UTF-8 CJK characters = 258 bytes > 256 bytes.
    with pytest.raises(BudgetError):
        encrypt_envelope("\u4e2d" * 86, "ledger-pass")

    with pytest.raises(BudgetError):
        encrypt_envelope("a" * 33, "ledger-pass", bucket_override=32)

    with pytest.raises(BudgetError):
        encrypt_envelope("short", "ledger-pass", bucket_override=48)


def test_empty_passphrase_rejected_with_config_error() -> None:
    with pytest.raises(ConfigError):
        encrypt_envelope("hello", "")


def test_invalid_encode_carrier_rejected_with_config_error(fast_kdf: None) -> None:
    for disallowed in (0x06, 0x99, 0xFF):
        with pytest.raises(ConfigError):
            encrypt_envelope("hello", "ledger-pass", carrier_id=disallowed)


@pytest.mark.parametrize(
    "bad_raw",
    [
        b"\x22" + bytes((0x00, 0x00)) + b"\x00" * SALT_BYTES,  # bad version
        bytes((PROTOCOL_VERSION_V2, 0x00, CARRIER_CUSTOM_COVER)) + b"\x00" * SALT_BYTES,  # (0x21, 0xFE) forbidden
        bytes((PROTOCOL_VERSION_V1, pack_header_flags(1, 0, 0, 0), 0x00)) + b"\x00" * SALT_BYTES,  # PQC mode=1
        bytes((PROTOCOL_VERSION, pack_header_flags(1, 0, 0, 0), 0x00)) + b"\x00" * SALT_BYTES,  # PQC mode=1
        bytes((PROTOCOL_VERSION, pack_header_flags(0, 1, 0, 0), 0x00)) + b"\x00" * SALT_BYTES,  # kdf_profile=1
        bytes((PROTOCOL_VERSION, pack_header_flags(0, 7, 0, 0), 0x00)) + b"\x00" * SALT_BYTES,  # kdf_profile=7
        bytes((PROTOCOL_VERSION, pack_header_flags(0, 0, 0, 1), 0x00)) + b"\x00" * SALT_BYTES,  # reserved=01
        bytes((PROTOCOL_VERSION, pack_header_flags(0, 0, 0, 2), 0x00)) + b"\x00" * SALT_BYTES,  # reserved=10
        bytes((PROTOCOL_VERSION, pack_header_flags(0, 0, 0, 3), 0x00)) + b"\x00" * SALT_BYTES,  # reserved=11
        bytes((PROTOCOL_VERSION, 0x00, 0x06)) + b"\x00" * SALT_BYTES,  # disallowed carrier_id
        bytes((PROTOCOL_VERSION, 0x00, 0x99)) + b"\x00" * SALT_BYTES,  # disallowed carrier_id
        bytes((PROTOCOL_VERSION, 0x00, 0xFF)) + b"\x00" * SALT_BYTES,  # disallowed carrier_id
        b"\x20\x00",  # truncated preamble
    ],
)
def test_pre_kdf_validation_rejects_before_argon2id(bad_raw: bytes) -> None:
    with patch.object(crypto_mod, "Argon2id") as argon_spy:
        with pytest.raises(SebaldVerificationError) as exc_info:
            parse_and_validate_preamble(bad_raw)
        assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE
        argon_spy.assert_not_called()


def test_wrong_key_aad_tamper_and_ciphertext_flip_uniform_error(fast_kdf: None) -> None:
    secret_plain = "confidential-note-77"
    secret_pass = "super-secret-passphrase-99"
    env = encrypt_envelope(secret_plain, secret_pass)

    # Wrong key derived from wrong passphrase
    wrong_root = crypto_mod.derive_root_key("wrong-passphrase", env.preamble.salt, 0)
    wrong_keys = expand_subkeys(wrong_root)
    with pytest.raises(SebaldVerificationError) as exc1:
        decrypt_frame(env.preamble, env.wire_frame, wrong_keys.enc_key)
    assert str(exc1.value) == VERIFICATION_FAILED_MESSAGE
    assert exc1.value.__cause__ is None
    assert secret_plain not in str(exc1.value)
    assert secret_pass not in str(exc1.value)

    # Tampered preamble (salt byte flipped) passed as AAD
    tampered_salt = bytearray(env.preamble.raw)
    tampered_salt[-1] ^= 0x01
    tampered_preamble = parse_and_validate_preamble(bytes(tampered_salt))
    with pytest.raises(SebaldVerificationError) as exc2:
        decrypt_frame(tampered_preamble, env.wire_frame, env.keys.enc_key)
    assert str(exc2.value) == VERIFICATION_FAILED_MESSAGE

    # Flipped ciphertext / tag byte
    for idx in (0, NONCE_BYTES, len(env.wire_frame) - 1):
        bad_frame = bytearray(env.wire_frame)
        bad_frame[idx] ^= 0x80
        with pytest.raises(SebaldVerificationError) as exc3:
            decrypt_frame(env.preamble, bytes(bad_frame), env.keys.enc_key)
        assert str(exc3.value) == VERIFICATION_FAILED_MESSAGE


def test_nonzero_inner_zero_padding_rejected(fast_kdf: None) -> None:
    preamble = build_preamble(bucket_id=0, carrier_id=CARRIER_NEUTRAL_PROSE)
    enc_key = b"\x42" * 32
    nonce = b"\x11" * NONCE_BYTES
    msg = b"hi"
    inner = struct.pack(">H", len(msg)) + msg + b"\x01" + b"\x00" * (32 - len(msg) - 1)
    ct = AESGCM(enc_key).encrypt(nonce, inner, preamble.raw)
    with pytest.raises(SebaldVerificationError) as exc_info:
        decrypt_frame(preamble, nonce + ct, enc_key)
    assert str(exc_info.value) == VERIFICATION_FAILED_MESSAGE


def test_derive_root_key_defensive_profile_check() -> None:
    with patch.object(crypto_mod, "Argon2id") as argon_spy:
        with pytest.raises(SebaldVerificationError):
            derive_root_key("pass", b"\x00" * SALT_BYTES, kdf_profile=2)
        argon_spy.assert_not_called()


def test_version_carrier_defaults_and_0x21_0xfe_rejected() -> None:
    assert PROTOCOL_VERSION_V1 == 0x20
    assert PROTOCOL_VERSION_V2 == 0x21
    assert PROTOCOL_VERSION == PROTOCOL_VERSION_V2

    p_neutral = build_preamble(bucket_id=0, carrier_id=CARRIER_NEUTRAL_PROSE)
    assert p_neutral.version == PROTOCOL_VERSION_V2

    p_custom = build_preamble(bucket_id=0, carrier_id=CARRIER_CUSTOM_COVER)
    assert p_custom.version == PROTOCOL_VERSION_V1

    with pytest.raises(ConfigError):
        build_preamble(bucket_id=0, carrier_id=CARRIER_CUSTOM_COVER, version=PROTOCOL_VERSION_V2)

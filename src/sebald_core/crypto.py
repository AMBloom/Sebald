"""Cryptographic envelope, pre-KDF validation, and key derivation for Sebald 2.0.

All primitives come directly from ``pyca/cryptography``:
- Argon2id (RFC 9106 memory-constrained baseline: t=3, m=65536 KiB, p=4, len=32)
- HKDF-SHA256 for domain-separated 32-byte subkeys
- HMAC-SHA256 for stride sampling and lexicon permutation streams
- AES-256-GCM with the exact 19-byte binary preamble as Associated Data (AAD)
"""

from __future__ import annotations

import os
import struct
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hmac import HMAC
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from sebald_core.errors import BudgetError, ConfigError, SebaldVerificationError

PROTOCOL_VERSION_V1: int = 0x20
PROTOCOL_VERSION_V2: int = 0x21
PROTOCOL_VERSION: int = PROTOCOL_VERSION_V2
MODE_SYMMETRIC: int = 0
MODE_HYBRID_PQC_RESERVED: int = 1
KDF_PROFILE_ARGON2ID_BASELINE: int = 0

ARGON2ID_ITERATIONS: int = 3
ARGON2ID_MEMORY_COST_KIB: int = 65536
ARGON2ID_LANES: int = 4
ARGON2ID_KEY_LEN: int = 32

BUCKET_SIZES: dict[int, int] = {
    0: 32,
    1: 64,
    2: 128,
    3: 256,
}
BUCKET_IDS_BY_SIZE: dict[int, int] = {size: bid for bid, size in BUCKET_SIZES.items()}
MAX_PLAINTEXT_BYTES: int = 256

PREAMBLE_BYTES: int = 19
SALT_BYTES: int = 16
NONCE_BYTES: int = 12
TAG_BYTES: int = 16
LENGTH_PREFIX_BYTES: int = 2

CARRIER_NEUTRAL_PROSE: int = 0x00
CARRIER_CORRESPONDENCE: int = 0x01
CARRIER_FIELD_LOG: int = 0x02
CARRIER_PLAYBILL: int = 0x03
CARRIER_CULINARY: int = 0x04
CARRIER_MANIFEST: int = 0x05
CARRIER_CUSTOM_COVER: int = 0xFE

ALLOWED_ENCODE_CARRIER_IDS: frozenset[int] = frozenset({
    CARRIER_NEUTRAL_PROSE,
    CARRIER_CORRESPONDENCE,
    CARRIER_FIELD_LOG,
    CARRIER_PLAYBILL,
    CARRIER_CULINARY,
    CARRIER_MANIFEST,
    CARRIER_CUSTOM_COVER,
})
ALLOWED_DECODE_CARRIER_IDS: frozenset[int] = ALLOWED_ENCODE_CARRIER_IDS
ALLOWED_V1_CARRIER_IDS: frozenset[int] = ALLOWED_ENCODE_CARRIER_IDS
ALLOWED_V2_CARRIER_IDS: frozenset[int] = frozenset({
    CARRIER_NEUTRAL_PROSE,
    CARRIER_CORRESPONDENCE,
    CARRIER_FIELD_LOG,
    CARRIER_PLAYBILL,
    CARRIER_CULINARY,
    CARRIER_MANIFEST,
})


def default_version_for_carrier(carrier_id: int) -> int:
    """Return the default wire protocol version for ``carrier_id``."""
    if carrier_id not in ALLOWED_ENCODE_CARRIER_IDS:
        raise ConfigError(f"Unsupported carrier_id for encode: 0x{carrier_id:02x}.")
    if carrier_id == CARRIER_CUSTOM_COVER:
        return PROTOCOL_VERSION_V1
    return PROTOCOL_VERSION_V2

HKDF_INFO_ENC: bytes = b"sebald-2.0/enc-key"
HKDF_INFO_STRIDE: bytes = b"sebald-2.0/stride-key"
HKDF_INFO_LEX_PERM: bytes = b"sebald-2.0/lex-perm-key"


@dataclass(frozen=True, slots=True)
class Preamble:
    """Validated 19-byte Sebald 2.0 binary preamble."""

    version: int
    mode: int
    kdf_profile: int
    reserved: int
    bucket_id: int
    carrier_id: int
    salt: bytes
    raw: bytes

    @property
    def bucket_size(self) -> int:
        return BUCKET_SIZES[self.bucket_id]


@dataclass(frozen=True, slots=True)
class DerivedKeys:
    """Domain-separated 32-byte subkeys derived via HKDF-SHA256."""

    enc_key: bytes
    stride_key: bytes
    lex_perm_key: bytes


@dataclass(frozen=True, slots=True)
class EncryptedEnvelope:
    """In-memory encrypted envelope ready for steganographic embedding."""

    preamble: Preamble
    wire_frame: bytes
    keys: DerivedKeys


@dataclass(frozen=True, slots=True)
class DecodedPayload:
    """Verified decoded plaintext and authenticated header metadata."""

    plaintext: str
    preamble: Preamble
    bucket_size: int


def validate_passphrase(passphrase: str) -> None:
    """Reject empty passphrases with ``ConfigError``."""
    if not isinstance(passphrase, str) or passphrase == "":
        raise ConfigError("Passphrase must not be empty.")


def select_bucket(byte_len: int, bucket_override: int | None = None) -> tuple[int, int]:
    """Select the smallest fitting bucket tier or validate an explicit override."""
    if byte_len < 0 or byte_len > MAX_PLAINTEXT_BYTES:
        raise BudgetError(
            f"Plaintext length {byte_len} bytes exceeds maximum of {MAX_PLAINTEXT_BYTES} UTF-8 bytes."
        )

    if bucket_override is not None:
        if bucket_override not in BUCKET_IDS_BY_SIZE:
            raise BudgetError(
                f"Invalid bucket size {bucket_override}; expected one of {sorted(BUCKET_IDS_BY_SIZE)}."
            )
        if bucket_override < byte_len:
            raise BudgetError(
                f"Plaintext length {byte_len} bytes does not fit in bucket size {bucket_override} bytes."
            )
        return BUCKET_IDS_BY_SIZE[bucket_override], bucket_override

    for bid in sorted(BUCKET_SIZES):
        size = BUCKET_SIZES[bid]
        if byte_len <= size:
            return bid, size

    raise BudgetError(f"Plaintext length {byte_len} bytes exceeds maximum budget.")


def pack_header_flags(
    mode: int,
    kdf_profile: int,
    bucket_id: int,
    reserved: int = 0,
) -> int:
    """Pack ``header_flags`` byte: mode(1) | kdf_profile(3) | reserved(2) | bucket_id(2)."""
    return (
        ((mode & 0x1) << 7)
        | ((kdf_profile & 0x7) << 4)
        | ((reserved & 0x3) << 2)
        | (bucket_id & 0x3)
    )


def unpack_header_flags(flags: int) -> tuple[int, int, int, int]:
    """Unpack ``header_flags`` into ``(mode, kdf_profile, reserved, bucket_id)``."""
    mode = (flags >> 7) & 0x1
    kdf_profile = (flags >> 4) & 0x7
    reserved = (flags >> 2) & 0x3
    bucket_id = flags & 0x3
    return mode, kdf_profile, reserved, bucket_id


def build_preamble(
    bucket_id: int,
    carrier_id: int = CARRIER_NEUTRAL_PROSE,
    *,
    salt: bytes | None = None,
    version: int | None = None,
) -> Preamble:
    """Construct a validated 19-byte preamble with fresh CSPRNG salt by default."""
    if bucket_id not in BUCKET_SIZES:
        raise BudgetError(f"Invalid bucket_id: {bucket_id}.")
    if carrier_id not in ALLOWED_ENCODE_CARRIER_IDS:
        raise ConfigError(f"Unsupported carrier_id for encode: 0x{carrier_id:02x}.")

    resolved_version = default_version_for_carrier(carrier_id) if version is None else version
    if resolved_version not in (PROTOCOL_VERSION_V1, PROTOCOL_VERSION_V2):
        raise ConfigError(f"Unsupported protocol version for encode: 0x{resolved_version:02x}.")
    if resolved_version == PROTOCOL_VERSION_V2 and carrier_id not in ALLOWED_V2_CARRIER_IDS:
        raise ConfigError(
            f"Carrier 0x{carrier_id:02x} is not permitted with wire version 0x{resolved_version:02x}."
        )

    resolved_salt = os.urandom(SALT_BYTES) if salt is None else salt
    if len(resolved_salt) != SALT_BYTES:
        raise ConfigError(f"Salt must be exactly {SALT_BYTES} bytes.")

    flags = pack_header_flags(
        mode=MODE_SYMMETRIC,
        kdf_profile=KDF_PROFILE_ARGON2ID_BASELINE,
        bucket_id=bucket_id,
        reserved=0,
    )
    raw = bytes((resolved_version, flags, carrier_id)) + resolved_salt
    return Preamble(
        version=resolved_version,
        mode=MODE_SYMMETRIC,
        kdf_profile=KDF_PROFILE_ARGON2ID_BASELINE,
        reserved=0,
        bucket_id=bucket_id,
        carrier_id=carrier_id,
        salt=resolved_salt,
        raw=raw,
    )


def parse_and_validate_preamble(
    raw: bytes,
    *,
    expected_version: int | None = None,
    allowed_carriers: frozenset[int] | None = None,
) -> Preamble:
    """Pre-KDF allowlist validator for the 19-byte preamble.

    MUST be executed before calling ``derive_root_key`` / ``Argon2id`` so crafted
    headers cannot trigger CPU/memory DoS or bypass allowlisted parameters.
    """
    if len(raw) != PREAMBLE_BYTES:
        raise SebaldVerificationError()

    version = raw[0]
    flags = raw[1]
    carrier_id = raw[2]
    salt = raw[3:]

    mode, kdf_profile, reserved, bucket_id = unpack_header_flags(flags)

    if (
        mode != MODE_SYMMETRIC
        or kdf_profile != KDF_PROFILE_ARGON2ID_BASELINE
        or reserved != 0
        or bucket_id not in BUCKET_SIZES
    ):
        raise SebaldVerificationError()

    if expected_version is not None:
        carriers = (
            allowed_carriers
            if allowed_carriers is not None
            else (
                ALLOWED_V2_CARRIER_IDS
                if expected_version == PROTOCOL_VERSION_V2
                else ALLOWED_V1_CARRIER_IDS
            )
        )
        if version != expected_version or carrier_id not in carriers:
            raise SebaldVerificationError()
    else:
        valid_v2 = version == PROTOCOL_VERSION_V2 and carrier_id in ALLOWED_V2_CARRIER_IDS
        valid_v1 = version == PROTOCOL_VERSION_V1 and carrier_id in ALLOWED_V1_CARRIER_IDS
        if not (valid_v2 or valid_v1):
            raise SebaldVerificationError()

    return Preamble(
        version=version,
        mode=mode,
        kdf_profile=kdf_profile,
        reserved=reserved,
        bucket_id=bucket_id,
        carrier_id=carrier_id,
        salt=salt,
        raw=bytes(raw),
    )


def derive_root_key(
    passphrase: str,
    salt: bytes,
    kdf_profile: int = KDF_PROFILE_ARGON2ID_BASELINE,
) -> bytes:
    """Derive the 32-byte root key using RFC 9106 Argon2id Profile 0."""
    if kdf_profile != KDF_PROFILE_ARGON2ID_BASELINE:
        raise SebaldVerificationError()
    if len(salt) != SALT_BYTES:
        raise SebaldVerificationError()

    kdf = Argon2id(
        salt=salt,
        length=ARGON2ID_KEY_LEN,
        iterations=ARGON2ID_ITERATIONS,
        lanes=ARGON2ID_LANES,
        memory_cost=ARGON2ID_MEMORY_COST_KIB,
    )
    return kdf.derive(passphrase.encode("utf-8"))


def expand_subkeys(root_key: bytes) -> DerivedKeys:
    """Expand the 32-byte root key into three domain-separated HKDF-SHA256 subkeys."""
    def _derive(info: bytes) -> bytes:
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=info,
        )
        return hkdf.derive(root_key)

    return DerivedKeys(
        enc_key=_derive(HKDF_INFO_ENC),
        stride_key=_derive(HKDF_INFO_STRIDE),
        lex_perm_key=_derive(HKDF_INFO_LEX_PERM),
    )


def hmac_sha256(key: bytes, message: bytes) -> bytes:
    """Compute HMAC-SHA256 using ``pyca/cryptography``."""
    mac = HMAC(key, hashes.SHA256())
    mac.update(message)
    return mac.finalize()


def wire_frame_size(bucket_size: int) -> int:
    """Return ciphertext wire-frame byte length: nonce(12) + ct(2+B) + tag(16) = B + 30."""
    return bucket_size + NONCE_BYTES + LENGTH_PREFIX_BYTES + TAG_BYTES


def encrypt_envelope(
    plaintext: str,
    passphrase: str,
    *,
    carrier_id: int = CARRIER_NEUTRAL_PROSE,
    bucket_override: int | None = None,
    version: int | None = None,
) -> EncryptedEnvelope:
    """Encrypt UTF-8 plaintext into an authenticated Sebald 2.0 envelope."""
    validate_passphrase(passphrase)

    encoded = plaintext.encode("utf-8")
    bucket_id, bucket_size = select_bucket(len(encoded), bucket_override=bucket_override)
    preamble = build_preamble(bucket_id=bucket_id, carrier_id=carrier_id, version=version)

    root_key = derive_root_key(passphrase, preamble.salt, preamble.kdf_profile)
    keys = expand_subkeys(root_key)

    inner = (
        struct.pack(">H", len(encoded))
        + encoded
        + (b"\x00" * (bucket_size - len(encoded)))
    )
    nonce = os.urandom(NONCE_BYTES)
    ct_and_tag = AESGCM(keys.enc_key).encrypt(nonce, inner, preamble.raw)
    wire_frame = nonce + ct_and_tag
    return EncryptedEnvelope(preamble=preamble, wire_frame=wire_frame, keys=keys)


def decrypt_frame(
    preamble: Preamble,
    wire_frame: bytes,
    enc_key: bytes,
) -> DecodedPayload:
    """Authenticate and decrypt a Sebald 2.0 wire frame.

    Any tag mismatch, length error, non-zero padding byte, or UTF-8 error
    raises ``SebaldVerificationError("Verification failed.")`` with ``from None``.
    """
    bucket_size = preamble.bucket_size
    expected_len = wire_frame_size(bucket_size)
    if len(wire_frame) != expected_len:
        raise SebaldVerificationError()

    nonce = wire_frame[:NONCE_BYTES]
    ct_and_tag = wire_frame[NONCE_BYTES:]

    try:
        inner = AESGCM(enc_key).decrypt(nonce, ct_and_tag, preamble.raw)
    except InvalidTag:
        raise SebaldVerificationError() from None

    if len(inner) != LENGTH_PREFIX_BYTES + bucket_size:
        raise SebaldVerificationError()

    (msg_len,) = struct.unpack(">H", inner[:LENGTH_PREFIX_BYTES])
    if msg_len > bucket_size:
        raise SebaldVerificationError()

    msg_end = LENGTH_PREFIX_BYTES + msg_len
    pad = inner[msg_end:]
    if any(b != 0 for b in pad):
        raise SebaldVerificationError()

    try:
        plaintext = inner[LENGTH_PREFIX_BYTES:msg_end].decode("utf-8")
    except UnicodeDecodeError:
        raise SebaldVerificationError() from None

    return DecodedPayload(
        plaintext=plaintext,
        preamble=preamble,
        bucket_size=bucket_size,
    )

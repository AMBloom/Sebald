"""Shared pytest fixtures for Sebald 2.0 tests.

Fast Argon2id parameters are strictly isolated to test fixtures and never
exposed as a production default or accepted in production header profiles.
"""

from __future__ import annotations

import pytest
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

import sebald_core.crypto as crypto_mod
import sebald_core.stego as stego_mod
from sebald_core.crypto import (
    ARGON2ID_KEY_LEN,
    KDF_PROFILE_ARGON2ID_BASELINE,
    SALT_BYTES,
)
from sebald_core.errors import SebaldVerificationError


def _test_only_fast_derive_root_key(
    passphrase: str,
    salt: bytes,
    kdf_profile: int = KDF_PROFILE_ARGON2ID_BASELINE,
) -> bytes:
    if kdf_profile != KDF_PROFILE_ARGON2ID_BASELINE:
        raise SebaldVerificationError()
    if len(salt) != SALT_BYTES:
        raise SebaldVerificationError()
    return Argon2id(
        salt=salt,
        length=ARGON2ID_KEY_LEN,
        iterations=1,
        lanes=1,
        memory_cost=64,
    ).derive(passphrase.encode("utf-8"))


@pytest.fixture()
def fast_kdf(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch ``derive_root_key`` with fast test-only Argon2id parameters."""
    monkeypatch.setattr(crypto_mod, "derive_root_key", _test_only_fast_derive_root_key)
    monkeypatch.setattr(stego_mod, "derive_root_key", _test_only_fast_derive_root_key)

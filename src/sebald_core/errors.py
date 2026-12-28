"""Exceptions for Sebald 2.0.

All decode and authentication failures raise ``SebaldVerificationError`` with a
constant, non-leaking message so callers cannot distinguish which check failed
or leak passphrases or plaintexts.
"""

from __future__ import annotations

VERIFICATION_FAILED_MESSAGE = "Verification failed."
WEAK_PASSPHRASE_MESSAGE = (
    "Passphrase does not meet minimum strength guidelines. "
    "Confirm weak-passphrase override to proceed."
)


class SebaldError(Exception):
    """Base exception for Sebald 2.0."""


class SebaldVerificationError(SebaldError):
    """Unified failure raised for all verification, framing, and decode errors."""

    def __init__(self, message: str = VERIFICATION_FAILED_MESSAGE) -> None:
        super().__init__(VERIFICATION_FAILED_MESSAGE)


class BudgetError(SebaldError):
    """Raised when plaintext exceeds 256 UTF-8 bytes or bucket override is invalid."""


class ConfigError(SebaldError):
    """Raised for invalid configuration, empty passphrase, carrier, or lexicon error."""


class WeakPassphraseError(SebaldError):
    """Raised when encode is attempted with a weak passphrase without explicit override."""

    def __init__(self, message: str = WEAK_PASSPHRASE_MESSAGE) -> None:
        super().__init__(WEAK_PASSPHRASE_MESSAGE)

/**
 * Exceptions for Sebald 2.0 (V.F.D.).
 *
 * All decode and authentication failures raise ``SebaldVerificationError`` with
 * a constant, non-leaking message so callers cannot distinguish which check
 * failed or leak passphrases or plaintexts.
 */

export const VERIFICATION_FAILED_MESSAGE = "Verification failed.";
export const WEAK_PASSPHRASE_MESSAGE =
  "Passphrase does not meet minimum strength guidelines. Confirm weak-passphrase override to proceed.";

/** Base error for Sebald 2.0. */
export class SebaldError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SebaldError";
  }
}

/** Unified failure raised for all verification, framing, and decode errors. */
export class SebaldVerificationError extends SebaldError {
  constructor(_message?: string) {
    super(VERIFICATION_FAILED_MESSAGE);
    this.name = "SebaldVerificationError";
  }
}

/** Raised when plaintext exceeds 256 UTF-8 bytes or cover/bucket budget fails. */
export class BudgetError extends SebaldError {
  constructor(message: string) {
    super(message);
    this.name = "BudgetError";
  }
}

/** Raised for invalid configuration, empty passphrase, carrier, or lexicon error. */
export class ConfigError extends SebaldError {
  constructor(message: string) {
    super(message);
    this.name = "ConfigError";
  }
}

/** Raised when encode is attempted with a weak passphrase without explicit override. */
export class WeakPassphraseError extends SebaldError {
  constructor(_message?: string) {
    super(WEAK_PASSPHRASE_MESSAGE);
    this.name = "WeakPassphraseError";
  }
}

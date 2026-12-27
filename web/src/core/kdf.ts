/**
 * Single-threaded WASM Argon2id Profile 0 key derivation (RFC 9106).
 *
 * Uses ``hash-wasm`` so the static bundle runs cleanly in a standard Web Worker
 * with zero ``SharedArrayBuffer`` / COOP / COEP dependency.
 */

import { argon2id } from "hash-wasm";

import { SebaldVerificationError } from "./errors";

export const KDF_PROFILE_ARGON2ID_BASELINE = 0;
export const ARGON2ID_ITERATIONS = 3;
export const ARGON2ID_MEMORY_COST_KIB = 65536;
export const ARGON2ID_LANES = 4;
export const ARGON2ID_KEY_LEN = 32;
export const SALT_BYTES = 16;

const _utf8Encoder = new TextEncoder();

/** Derive the 32-byte root key using RFC 9106 Argon2id Profile 0. */
export async function deriveRootKey(
  passphrase: string,
  salt: Uint8Array,
  kdfProfile: number = KDF_PROFILE_ARGON2ID_BASELINE,
): Promise<Uint8Array> {
  if (kdfProfile !== KDF_PROFILE_ARGON2ID_BASELINE) {
    throw new SebaldVerificationError();
  }
  if (salt.byteLength !== SALT_BYTES) {
    throw new SebaldVerificationError();
  }

  return argon2id({
    password: _utf8Encoder.encode(passphrase),
    salt,
    iterations: ARGON2ID_ITERATIONS,
    memorySize: ARGON2ID_MEMORY_COST_KIB,
    parallelism: ARGON2ID_LANES,
    hashLength: ARGON2ID_KEY_LEN,
    outputType: "binary",
  });
}

/**
 * Mutable provider seam for Vitest spying/patching of Argon2id in unit tests.
 * Production code never exposes KDF parameter overrides.
 */
export const kdfProvider: {
  deriveRootKey: typeof deriveRootKey;
} = {
  deriveRootKey,
};

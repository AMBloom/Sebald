/**
 * Test-only fast Argon2id spy helper.
 *
 * Strictly isolated to unit tests — never imported by production code.
 */

import { argon2id } from "hash-wasm";
import { vi } from "vitest";

import { SebaldVerificationError } from "../../src/core/errors";
import {
  KDF_PROFILE_ARGON2ID_BASELINE,
  SALT_BYTES,
  kdfProvider,
} from "../../src/core/kdf";

const _utf8 = new TextEncoder();

export function spyFastKdf() {
  return vi
    .spyOn(kdfProvider, "deriveRootKey")
    .mockImplementation(
      async (
        passphrase: string,
        salt: Uint8Array,
        kdfProfile: number = KDF_PROFILE_ARGON2ID_BASELINE,
      ): Promise<Uint8Array> => {
        if (kdfProfile !== KDF_PROFILE_ARGON2ID_BASELINE) {
          throw new SebaldVerificationError();
        }
        if (salt.byteLength !== SALT_BYTES) {
          throw new SebaldVerificationError();
        }
        return argon2id({
          password: _utf8.encode(passphrase),
          salt,
          iterations: 1,
          memorySize: 64,
          parallelism: 1,
          hashLength: 32,
          outputType: "binary",
        });
      },
    );
}

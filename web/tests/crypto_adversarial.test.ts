import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  CARRIER_CORRESPONDENCE,
  CARRIER_CUSTOM_COVER,
  CARRIER_NEUTRAL_PROSE,
  ConfigError,
  PREAMBLE_BYTES,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  SebaldVerificationError,
  VERIFICATION_FAILED_MESSAGE,
  buildPreamble,
  decodeDispatch,
  decryptFrame,
  encodeDispatch,
  encryptEnvelope,
  kdfProvider,
  loadLexicon,
  loadLexiconV2,
  packBytesToSlots,
  packHeaderFlags,
  parseAndValidatePreamble,
  preamblePositions,
  verifyLexiconWords,
} from "../src/core/index";
import { spyFastKdf } from "./helpers/fast_kdf";

describe("Crypto & Pre-KDF Adversarial Suite", () => {
  let kdfSpy: ReturnType<typeof spyFastKdf>;

  beforeEach(() => {
    kdfSpy = spyFastKdf();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("produces fresh salt/nonce on repeated encodes (outputs differ)", async () => {
    const a = await encodeDispatch("Identical dispatch text.", "test-passphrase");
    const b = await encodeDispatch("Identical dispatch text.", "test-passphrase");
    expect(a.dispatchText).not.toBe(b.dispatchText);

    const decA = await decodeDispatch(a.dispatchText, "test-passphrase");
    const decB = await decodeDispatch(b.dispatchText, "test-passphrase");
    expect(decA.plaintext).toBe("Identical dispatch text.");
    expect(decB.plaintext).toBe("Identical dispatch text.");
  });

  it("never invokes Argon2id when preamble header fails allowlist", async () => {
    const valid = await encodeDispatch("Quiet harbor note.", "gate-key");
    const canon = await loadLexicon();
    const baseWords = valid.dispatchText.split(/\s+/);
    const prePos = preamblePositions();
    const salt = new Uint8Array(16).fill(0x5a);

    const badHeaders = [
      new Uint8Array([0x22, packHeaderFlags(0, 0, 0, 0), 0x00, ...salt]),
      new Uint8Array([PROTOCOL_VERSION_V2, packHeaderFlags(0, 0, 0, 0), CARRIER_CUSTOM_COVER, ...salt]),
      new Uint8Array([PROTOCOL_VERSION_V1, packHeaderFlags(1, 0, 0, 0), 0x00, ...salt]),
      new Uint8Array([PROTOCOL_VERSION_V1, packHeaderFlags(0, 3, 0, 0), 0x00, ...salt]),
      new Uint8Array([PROTOCOL_VERSION_V1, packHeaderFlags(0, 0, 0, 1), 0x00, ...salt]),
      new Uint8Array([PROTOCOL_VERSION_V1, packHeaderFlags(0, 0, 0, 0), 0x77, ...salt]),
    ];

    for (const raw of badHeaders) {
      expect(() => parseAndValidatePreamble(raw)).toThrow(SebaldVerificationError);
      const mutated = [...baseWords];
      const slots = packBytesToSlots(raw);
      for (let i = 0; i < prePos.length; i++) {
        mutated[prePos[i]!] = canon[slots[i]!]!;
      }
      kdfSpy.mockClear();
      await expect(
        decodeDispatch(mutated.join(" "), "gate-key"),
      ).rejects.toMatchObject({
        name: "SebaldVerificationError",
        message: VERIFICATION_FAILED_MESSAGE,
      });
      expect(kdfSpy).not.toHaveBeenCalled();
    }

    // Explicitly verify 0 KDF calls on v2-lexicon-encoded invalid dispatches:
    // (0x21, 0xFE), 0x22, non-zero trailing pad bits, and truncated 0x21 dispatch.
    const canonV2 = await loadLexiconV2();
    const v2BadHeaders = [
      new Uint8Array([PROTOCOL_VERSION_V2, packHeaderFlags(0, 0, 0, 0), CARRIER_CUSTOM_COVER, ...salt]),
      new Uint8Array([0x22, packHeaderFlags(0, 0, 0, 0), 0x00, ...salt]),
    ];
    for (const raw of v2BadHeaders) {
      const mutated = [...baseWords];
      const slots = packBytesToSlots(raw);
      for (let i = 0; i < prePos.length; i++) {
        mutated[prePos[i]!] = canonV2[slots[i]!]!;
      }
      kdfSpy.mockClear();
      await expect(
        decodeDispatch(mutated.join(" "), "gate-key"),
      ).rejects.toMatchObject({
        name: "SebaldVerificationError",
        message: VERIFICATION_FAILED_MESSAGE,
      });
      expect(kdfSpy).not.toHaveBeenCalled();
    }

    const badPadRaw = new Uint8Array([PROTOCOL_VERSION_V2, packHeaderFlags(0, 0, 0, 0), 0x00, ...salt]);
    const badPadSlots = packBytesToSlots(badPadRaw);
    badPadSlots[badPadSlots.length - 1] = badPadSlots[badPadSlots.length - 1]! | 0b01;
    const badPadWords = [...baseWords];
    for (let i = 0; i < prePos.length; i++) {
      badPadWords[prePos[i]!] = canonV2[badPadSlots[i]!]!;
    }
    kdfSpy.mockClear();
    await expect(
      decodeDispatch(badPadWords.join(" "), "gate-key"),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);
    expect(kdfSpy).not.toHaveBeenCalled();

    kdfSpy.mockClear();
    await expect(
      decodeDispatch(baseWords.slice(0, 50).join(" "), "gate-key"),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);
    expect(kdfSpy).not.toHaveBeenCalled();

    // Reject (0x21, 0xFE) on encode with ConfigError
    expect(() => buildPreamble(0, CARRIER_CUSTOM_COVER, { version: PROTOCOL_VERSION_V2 })).toThrow(ConfigError);
  });

  it("rejects tampered ciphertext/tag/nonce/AAD uniformly", async () => {
    const env = await encryptEnvelope("Authenticated payload.", "aad-key", {
      carrierId: CARRIER_NEUTRAL_PROSE,
    });

    // Wrong AAD (valid alternate carrier_id)
    const wrongPreamble = buildPreamble(
      env.preamble.bucketId,
      CARRIER_CORRESPONDENCE,
      { salt: env.preamble.salt },
    );
    await expect(
      decryptFrame(wrongPreamble, env.wireFrame, env.keys.encKey),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);

    // Flipped nonce bit
    const badNonce = new Uint8Array(env.wireFrame);
    badNonce[0] = badNonce[0]! ^ 0x01;
    await expect(
      decryptFrame(env.preamble, badNonce, env.keys.encKey),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);

    // Flipped auth tag bit
    const badTag = new Uint8Array(env.wireFrame);
    badTag[badTag.length - 1] = badTag[badTag.length - 1]! ^ 0x80;
    await expect(
      decryptFrame(env.preamble, badTag, env.keys.encKey),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);

    // Truncated wire frame
    await expect(
      decryptFrame(
        env.preamble,
        env.wireFrame.subarray(0, env.wireFrame.length - 1),
        env.keys.encKey,
      ),
    ).rejects.toThrow(VERIFICATION_FAILED_MESSAGE);
  });

  it("rejects non-zero inner padding bytes and invalid UTF-8 uniformly", async () => {
    const preamble = buildPreamble(0, CARRIER_NEUTRAL_PROSE);
    const keyBytes = crypto.getRandomValues(new Uint8Array(32));
    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const aesKey = await crypto.subtle.importKey(
      "raw",
      keyBytes,
      { name: "AES-GCM" },
      false,
      ["encrypt"],
    );

    // 1) Non-zero trailing inner pad byte
    const badPadInner = new Uint8Array(34);
    badPadInner[1] = 2; // length = 2
    badPadInner[2] = 0x61; // 'a'
    badPadInner[3] = 0x62; // 'b'
    badPadInner[33] = 0x01; // non-zero pad!
    const badPadCt = new Uint8Array(
      await crypto.subtle.encrypt(
        {
          name: "AES-GCM",
          iv: nonce,
          additionalData: new Uint8Array(preamble.raw),
        },
        aesKey,
        badPadInner,
      ),
    );
    const badPadFrame = new Uint8Array(nonce.length + badPadCt.length);
    badPadFrame.set(nonce, 0);
    badPadFrame.set(badPadCt, nonce.length);
    await expect(decryptFrame(preamble, badPadFrame, keyBytes)).rejects.toThrow(
      VERIFICATION_FAILED_MESSAGE,
    );

    // 2) Invalid UTF-8 bytes
    const badUtf8Inner = new Uint8Array(34);
    badUtf8Inner[1] = 2;
    badUtf8Inner[2] = 0xff;
    badUtf8Inner[3] = 0xfe;
    const badUtf8Ct = new Uint8Array(
      await crypto.subtle.encrypt(
        {
          name: "AES-GCM",
          iv: nonce,
          additionalData: new Uint8Array(preamble.raw),
        },
        aesKey,
        badUtf8Inner,
      ),
    );
    const badUtf8Frame = new Uint8Array(nonce.length + badUtf8Ct.length);
    badUtf8Frame.set(nonce, 0);
    badUtf8Frame.set(badUtf8Ct, nonce.length);
    await expect(decryptFrame(preamble, badUtf8Frame, keyBytes)).rejects.toThrow(
      VERIFICATION_FAILED_MESSAGE,
    );

    // 3) Length prefix > bucketSize
    const badLenInner = new Uint8Array(34);
    badLenInner[1] = 40;
    const badLenCt = new Uint8Array(
      await crypto.subtle.encrypt(
        {
          name: "AES-GCM",
          iv: nonce,
          additionalData: new Uint8Array(preamble.raw),
        },
        aesKey,
        badLenInner,
      ),
    );
    const badLenFrame = new Uint8Array(nonce.length + badLenCt.length);
    badLenFrame.set(nonce, 0);
    badLenFrame.set(badLenCt, nonce.length);
    await expect(decryptFrame(preamble, badLenFrame, keyBytes)).rejects.toThrow(
      VERIFICATION_FAILED_MESSAGE,
    );
  });

  it("rejects mismatched lexicon SHA-256 checksum with ConfigError", async () => {
    const words = await loadLexicon();
    await expect(
      verifyLexiconWords(words, "0".repeat(64)),
    ).rejects.toThrow(ConfigError);
  });

  it("rejects empty passphrase with ConfigError", async () => {
    await expect(encodeDispatch("hi", "")).rejects.toThrow(ConfigError);
    await expect(decodeDispatch("anything", "")).rejects.toThrow(ConfigError);
    expect(PREAMBLE_BYTES).toBe(19);
    expect(kdfProvider.deriveRootKey).toBeDefined();
  });
});

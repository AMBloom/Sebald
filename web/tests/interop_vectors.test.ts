import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it, vi } from "vitest";

import {
  LEXICON_V1_SHA256,
  PREAMBLE_BYTES,
  SebaldVerificationError,
  VERIFICATION_FAILED_MESSAGE,
  buildPreamble,
  computeHighlightSpans,
  computeLexiconSha256,
  decodeDispatch,
  expandSubkeys,
  extractDispatchBody,
  kdfProvider,
  loadLexicon,
  packBytesToSlots,
  parseAndValidatePreamble,
  payloadPositions,
  permuteLexicon,
  sampleStride,
  tokenize,
  tokenizeWithSpans,
  unpackHeaderFlags,
  unpackSlotsToBytes,
} from "../src/core/index";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vectorsPath = path.resolve(
  __dirname,
  "../../tests/vectors/v1_interop.json",
);
const vectors = JSON.parse(fs.readFileSync(vectorsPath, "utf-8"));

function hexToBytes(hex: string): Uint8Array {
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = Number.parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

function bytesToHex(bytes: Uint8Array): string {
  let out = "";
  for (let i = 0; i < bytes.length; i++) {
    out += bytes[i]!.toString(16).padStart(2, "0");
  }
  return out;
}

describe("Python v1.0.0 Golden Interop Vectors (Real RFC 9106 Argon2id)", () => {
  it("matches lexicon integrity digest", async () => {
    const words = await loadLexicon();
    expect(words.length).toBe(2048);
    expect(await computeLexiconSha256(words)).toBe(LEXICON_V1_SHA256);
    expect(vectors.meta.lexicon_v1_sha256).toBe(LEXICON_V1_SHA256);
  });

  it("matches preamble pack/unpack vectors byte-for-byte", () => {
    for (const vec of vectors.preamble_vectors) {
      const salt = hexToBytes(vec.salt_hex);
      const built = buildPreamble(vec.bucket_id, vec.carrier_id, { salt });
      expect(bytesToHex(built.raw)).toBe(vec.raw_hex);
      expect(packBytesToSlots(built.raw)).toEqual(vec.slots);

      const unpacked = unpackSlotsToBytes(vec.slots, PREAMBLE_BYTES);
      expect(bytesToHex(unpacked)).toBe(vec.raw_hex);

      const parsed = parseAndValidatePreamble(unpacked);
      expect(parsed.version).toBe(vec.version);
      expect(parsed.bucketSize).toBe(vec.bucket_size);
      expect(parsed.carrierId).toBe(vec.carrier_id);
      const [mode, kdfProfile, reserved, bucketId] = unpackHeaderFlags(
        parsed.raw[1]!,
      );
      expect(mode).toBe(vec.mode);
      expect(kdfProfile).toBe(vec.kdf_profile);
      expect(reserved).toBe(vec.reserved);
      expect(bucketId).toBe(vec.bucket_id);
    }
  });

  it("matches real unpatched RFC 9106 Profile 0 Argon2id + HKDF-SHA256 subkeys", async () => {
    const kv = vectors.kdf_vector;
    const salt = hexToBytes(kv.salt_hex);
    const rootKey = await kdfProvider.deriveRootKey(kv.passphrase, salt, 0);
    expect(bytesToHex(rootKey)).toBe(kv.root_key_hex);

    const subkeys = await expandSubkeys(rootKey);
    expect(bytesToHex(subkeys.encKey)).toBe(kv.enc_key_hex);
    expect(bytesToHex(subkeys.strideKey)).toBe(kv.stride_key_hex);
    expect(bytesToHex(subkeys.lexPermKey)).toBe(kv.lex_perm_key_hex);
  });

  it("matches Fisher-Yates lexicon permutation and keyed [3, 9] stride sequence", async () => {
    const kv = vectors.kdf_vector;
    const ls = vectors.lexicon_and_stride;
    const lexPermKey = hexToBytes(kv.lex_perm_key_hex);
    const strideKey = hexToBytes(kv.stride_key_hex);

    const { permuted } = await permuteLexicon(lexPermKey);
    expect(await computeLexiconSha256(permuted)).toBe(ls.permuted_sha256);
    expect(permuted.slice(0, 32)).toEqual(ls.permuted_head);
    expect(permuted.slice(1008, 1040)).toEqual(ls.permuted_mid);
    expect(permuted.slice(2016, 2048)).toEqual(ls.permuted_tail);

    const strides: number[] = [];
    for (let i = 0; i < 208; i++) {
      strides.push(await sampleStride(strideKey, i));
    }
    expect(strides).toEqual(ls.strides);
    expect(await payloadPositions(strideKey, 208)).toEqual(
      ls.payload_positions_208,
    );
  });

  it("matches canonical tokenizer, Unicode code-point spans, and boundary extraction", () => {
    for (const vec of vectors.tokenizer_vectors) {
      expect(tokenize(vec.input), vec.name).toEqual(vec.expected_tokens);
      expect(tokenizeWithSpans(vec.input), vec.name).toEqual(
        vec.expected_spans,
      );
    }
    for (const bv of vectors.boundary_vectors) {
      expect(extractDispatchBody(bv.input), bv.name).toBe(bv.expected_body);
    }
  });

  it("decodes all Python v1.0.0 round-trip vectors across all 4 buckets and 7 carriers", async () => {
    for (const vec of vectors.roundtrip_vectors) {
      const decoded = await decodeDispatch(vec.dispatch_text, vec.passphrase);
      expect(decoded.plaintext, vec.name).toBe(vec.plaintext);
      expect(decoded.preamble.carrierId, vec.name).toBe(vec.carrier_id);
      expect(decoded.bucketSize, vec.name).toBe(vec.bucket_size);

      if (vec.body_only_text !== null) {
        const bodyDecoded = await decodeDispatch(
          vec.body_only_text,
          vec.passphrase,
        );
        expect(bodyDecoded.plaintext, `${vec.name} body-only`).toBe(
          vec.plaintext,
        );
        expect(bodyDecoded.preamble.carrierId, `${vec.name} body-only`).toBe(
          vec.carrier_id,
        );
      }

      const highlights = computeHighlightSpans(
        vec.dispatch_text,
        vec.preamble_positions,
        vec.payload_positions,
      );
      expect(highlights, `${vec.name} highlights`).toEqual(vec.highlight_spans);
    }
  });

  it("rejects all negative preamble and slot pad-bit vectors", () => {
    for (const neg of vectors.negative_vectors.invalid_preambles) {
      expect(
        () => parseAndValidatePreamble(hexToBytes(neg.raw_hex)),
        neg.name,
      ).toThrow(SebaldVerificationError);
    }
    expect(() =>
      unpackSlotsToBytes(
        vectors.negative_vectors.invalid_slot_pad_bits.preamble_slots,
        PREAMBLE_BYTES,
      ),
    ).toThrow(VERIFICATION_FAILED_MESSAGE);
    expect(() =>
      unpackSlotsToBytes(
        vectors.negative_vectors.invalid_slot_pad_bits.payload_32b_slots,
        62,
      ),
    ).toThrow(VERIFICATION_FAILED_MESSAGE);
  });

  it("rejects all negative dispatch vectors with unified message and pre-KDF gate", async () => {
    for (const neg of vectors.negative_vectors.invalid_dispatches) {
      const spy = vi.spyOn(kdfProvider, "deriveRootKey");
      try {
        await expect(
          decodeDispatch(neg.dispatch_text, neg.passphrase),
          neg.name,
        ).rejects.toMatchObject({
          name: "SebaldVerificationError",
          message: VERIFICATION_FAILED_MESSAGE,
        });
        if (neg.expect_kdf_called) {
          expect(spy, `${neg.name} expected KDF`).toHaveBeenCalledTimes(1);
        } else {
          expect(spy, `${neg.name} must not call KDF`).not.toHaveBeenCalled();
        }
      } finally {
        spy.mockRestore();
      }
    }
  });
});

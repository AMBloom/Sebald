/**
 * 11-bit steganographic packing, keyed variable stride, encode/decode codec,
 * and Unicode code-point highlight span computation.
 */

import {
  ALLOWED_V1_CARRIER_IDS,
  ALLOWED_V2_CARRIER_IDS,
  BUCKET_SIZES,
  CARRIER_NEUTRAL_PROSE,
  PREAMBLE_BYTES,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  type DecodedPayload,
  type Preamble,
  decryptFrame,
  encryptEnvelope,
  expandSubkeys,
  hmacSha256WithKey,
  importHmacKey,
  parseAndValidatePreamble,
  validatePassphrase,
  wireFrameSize,
} from "./crypto";
import { ConfigError, SebaldVerificationError } from "./errors";
import {
  type FillerRng,
  renderNeutralProse,
  renderNeutralProseV2,
} from "./filler";
import { kdfProvider } from "./kdf";
import {
  LEXICON_SIZE,
  canonicalIndexMap,
  canonicalIndexMapV2,
  loadLexicon,
  loadLexiconV2,
  permuteLexicon,
} from "./lexicon";
import {
  BODY_END_RE,
  BODY_START_RE,
  extractDispatchBody,
  normalizeCoverText,
  tokenize,
  tokenizeWithSpans,
  translateDashes,
} from "./tokenize";

export const BITS_PER_SLOT = 11;
export const SLOT_MASK = (1 << BITS_PER_SLOT) - 1; // 0x7FF (2047)
export const PREAMBLE_SLOTS = 14;
export const PREAMBLE_STRIDE = 6;
export const STRIDE_MIN = 3;
export const STRIDE_MAX = 9;
export const STRIDE_SPAN = STRIDE_MAX - STRIDE_MIN + 1; // 7
export const STRIDE_REJECT_LIMIT = Math.floor(256 / STRIDE_SPAN) * STRIDE_SPAN; // 252

const _TIER_NAMES: Readonly<Record<number, string>> = Object.freeze({
  0: "Micro",
  1: "Standard",
  2: "Extended",
  3: "Maximum",
});

/** Computed capacity metrics for one bucket tier. */
export interface CapacityTier {
  readonly name: string;
  readonly bucket_id: number;
  readonly max_plaintext_bytes: number;
  readonly wire_bytes: number;
  readonly payload_slots: number;
  readonly payload_pad_bits: number;
  readonly total_slots: number;
  readonly mean_words: number;
  readonly worst_case_words: number;
}

/** Result returned by ``encodeDispatch``. */
export interface EncodeResult {
  readonly dispatchText: string;
  readonly bucketSize: number;
  readonly carrierId: number;
  readonly preamblePositions: readonly number[];
  readonly payloadPositions: readonly number[];
  readonly totalTokens: number;
  readonly version: number;
}

/** Highlight span returned for local-only Reveal Cadence preview. */
export interface HighlightSpan {
  readonly start: number;
  readonly end: number;
  readonly kind: "preamble" | "payload";
}

/** Return ``[slotCount, trailingPadBits]`` for ``byteLen`` bytes at 11 bits/slot. */
export function slotsForBytes(
  byteLen: number,
): readonly [slotCount: number, padBits: number] {
  const totalBits = byteLen * 8;
  const slotCount = Math.floor((totalBits + BITS_PER_SLOT - 1) / BITS_PER_SLOT);
  const padBits = slotCount * BITS_PER_SLOT - totalBits;
  return [slotCount, padBits];
}

/** Compute capacity tiers from the canonical wire-frame and stride constants. */
export function capacityTable(): readonly CapacityTier[] {
  const meanStride = Math.floor((STRIDE_MIN + STRIDE_MAX) / 2); // 6
  const tiers: CapacityTier[] = [];
  for (const bid of [0, 1, 2, 3]) {
    const maxBytes = BUCKET_SIZES[bid]!;
    const wBytes = wireFrameSize(maxBytes);
    const [pSlots, pPad] = slotsForBytes(wBytes);
    const totalSlots = PREAMBLE_SLOTS + pSlots;
    const meanWords = PREAMBLE_SLOTS * PREAMBLE_STRIDE + pSlots * meanStride;
    const worstWords = PREAMBLE_SLOTS * PREAMBLE_STRIDE + pSlots * STRIDE_MAX;
    tiers.push({
      name: _TIER_NAMES[bid]!,
      bucket_id: bid,
      max_plaintext_bytes: maxBytes,
      wire_bytes: wBytes,
      payload_slots: pSlots,
      payload_pad_bits: pPad,
      total_slots: totalSlots,
      mean_words: meanWords,
      worst_case_words: worstWords,
    });
  }
  return tiers;
}

/** Pack ``data`` into big-endian 11-bit slot indices with zero trailing pad bits. */
export function packBytesToSlots(data: Uint8Array): number[] {
  const [slotCount, padBits] = slotsForBytes(data.byteLength);
  let acc = 0n;
  for (let i = 0; i < data.byteLength; i++) {
    acc = (acc << 8n) | BigInt(data[i]!);
  }
  const padded = acc << BigInt(padBits);
  const mask = BigInt(SLOT_MASK);
  const slots: number[] = new Array<number>(slotCount);
  for (let i = 0; i < slotCount; i++) {
    const shift = BigInt((slotCount - 1 - i) * BITS_PER_SLOT);
    slots[i] = Number((padded >> shift) & mask);
  }
  return slots;
}

/** Unpack big-endian 11-bit slot indices and enforce zero trailing pad bits. */
export function unpackSlotsToBytes(
  slots: readonly number[],
  expectedByteLen: number,
): Uint8Array {
  const [expectedSlots, padBits] = slotsForBytes(expectedByteLen);
  if (slots.length !== expectedSlots) {
    throw new SebaldVerificationError();
  }

  let acc = 0n;
  for (const slot of slots) {
    if (!Number.isInteger(slot) || slot < 0 || slot >= LEXICON_SIZE) {
      throw new SebaldVerificationError();
    }
    acc = (acc << BigInt(BITS_PER_SLOT)) | BigInt(slot);
  }

  if (padBits > 0) {
    const padMask = (1n << BigInt(padBits)) - 1n;
    if ((acc & padMask) !== 0n) {
      throw new SebaldVerificationError();
    }
  }

  let value = acc >> BigInt(padBits);
  const out = new Uint8Array(expectedByteLen);
  for (let i = expectedByteLen - 1; i >= 0; i--) {
    out[i] = Number(value & 0xffn);
    value >>= 8n;
  }
  return out;
}

/** Return fixed 0-based token indices for the 14 preamble slots. */
export function preamblePositions(stride: number = PREAMBLE_STRIDE): number[] {
  const out: number[] = [];
  for (let k = 0; k < PREAMBLE_SLOTS; k++) {
    out.push((k + 1) * stride - 1);
  }
  return out;
}

async function _sampleStrideWithKey(
  cryptoKey: CryptoKey,
  slotIndex: number,
): Promise<number> {
  let counter = 0;
  while (true) {
    const msg = counter === 0 ? new Uint8Array(4) : new Uint8Array(8);
    const view = new DataView(msg.buffer);
    view.setUint32(0, slotIndex, false);
    if (counter !== 0) {
      view.setUint32(4, counter, false);
    }
    const digest = await hmacSha256WithKey(cryptoKey, msg);
    for (let i = 0; i < digest.length; i++) {
      const byte = digest[i]!;
      if (byte < STRIDE_REJECT_LIMIT) {
        return STRIDE_MIN + (byte % STRIDE_SPAN);
      }
    }
    counter += 1;
  }
}

/** Uniformly sample hop distance in ``[3, 9]`` via HMAC-SHA256 rejection sampling. */
export async function sampleStride(
  strideKey: Uint8Array,
  slotIndex: number,
): Promise<number> {
  const cryptoKey = await importHmacKey(strideKey);
  return _sampleStrideWithKey(cryptoKey, slotIndex);
}

/** Return keyed variable-stride 0-based token indices for payload slots. */
export async function payloadPositions(
  strideKey: Uint8Array,
  payloadSlotCount: number,
  startPos?: number,
): Promise<number[]> {
  const prePos = preamblePositions();
  let pos = startPos ?? prePos[prePos.length - 1]!;
  const cryptoKey = await importHmacKey(strideKey);
  const positions: number[] = [];
  for (let idx = 0; idx < payloadSlotCount; idx++) {
    pos += await _sampleStrideWithKey(cryptoKey, idx);
    positions.push(pos);
  }
  return positions;
}

function _tryResolvePreambleForVersion(
  preambleTokens: readonly string[],
  indexMap: ReadonlyMap<string, number>,
  expectedVersion: number,
  allowedCarriers: ReadonlySet<number>,
): Preamble | null {
  const slots: number[] = [];
  for (const tok of preambleTokens) {
    const idx = indexMap.get(tok);
    if (idx === undefined) {
      return null;
    }
    slots.push(idx);
  }

  try {
    const rawPreamble = unpackSlotsToBytes(slots, PREAMBLE_BYTES);
    return parseAndValidatePreamble(rawPreamble, {
      expectedVersion,
      allowedCarriers,
    });
  } catch (err) {
    if (err instanceof SebaldVerificationError) {
      return null;
    }
    throw err;
  }
}

/**
 * Resolve 14 preamble tokens strictly before invoking Argon2id.
 *
 * Resolution order:
 *   1. v2 (0x21) via ``lexicon_v2_nouns`` (``carrierId`` in ``0x00..0x05``)
 *   2. v1 (0x20) via ``lexicon_v1`` (``carrierId`` in ``0x00..0x05, 0xFE``)
 *
 * If neither validates pre-KDF, throws ``SebaldVerificationError("Verification failed.")``
 * with zero Argon2id invocations.
 */
export async function resolvePreamblePreKdf(
  preambleTokens: readonly string[],
): Promise<Preamble> {
  const candV2 = _tryResolvePreambleForVersion(
    preambleTokens,
    await canonicalIndexMapV2(),
    PROTOCOL_VERSION_V2,
    ALLOWED_V2_CARRIER_IDS,
  );
  if (candV2 !== null) {
    return candV2;
  }

  const candV1 = _tryResolvePreambleForVersion(
    preambleTokens,
    await canonicalIndexMap(),
    PROTOCOL_VERSION_V1,
    ALLOWED_V1_CARRIER_IDS,
  );
  if (candV1 !== null) {
    return candV1;
  }

  throw new SebaldVerificationError();
}

/** Encrypt and weave ``plaintext`` into archival dispatch prose. */
export async function encodeDispatch(
  plaintext: string,
  passphrase: string,
  options?: {
    carrierId?: number;
    bucketOverride?: number | null;
    version?: number;
    renderer?: (slotMap: ReadonlyMap<number, string>) => string;
    rng?: FillerRng;
  },
): Promise<EncodeResult> {
  const carrierId = options?.carrierId ?? CARRIER_NEUTRAL_PROSE;
  if (options?.renderer === undefined && carrierId !== CARRIER_NEUTRAL_PROSE) {
    throw new ConfigError(
      `Carrier 0x${carrierId.toString(16).padStart(2, "0")} requires an explicit renderer.`,
    );
  }

  const envelope = await encryptEnvelope(plaintext, passphrase, {
    carrierId,
    bucketOverride: options?.bucketOverride ?? null,
    ...(options?.version !== undefined ? { version: options.version } : {}),
  });

  const isV2 = envelope.preamble.version === PROTOCOL_VERSION_V2;
  const canonicalWords = isV2 ? await loadLexiconV2() : await loadLexicon();
  const { permuted } = await permuteLexicon(
    envelope.keys.lexPermKey,
    canonicalWords,
  );

  const preSlots = packBytesToSlots(envelope.preamble.raw);
  const prePos = preamblePositions();

  const paySlots = packBytesToSlots(envelope.wireFrame);
  const payPos = await payloadPositions(
    envelope.keys.strideKey,
    paySlots.length,
    prePos[prePos.length - 1]!,
  );

  const slotMap = new Map<number, string>();
  for (let i = 0; i < prePos.length; i++) {
    slotMap.set(prePos[i]!, canonicalWords[preSlots[i]!]!);
  }
  for (let i = 0; i < payPos.length; i++) {
    slotMap.set(payPos[i]!, permuted[paySlots[i]!]!);
  }

  const dispatchText =
    options?.renderer === undefined
      ? isV2
        ? renderNeutralProseV2(slotMap, canonicalWords, options?.rng)
        : renderNeutralProse(slotMap, options?.rng)
      : options.renderer(slotMap);

  // Self-verify slot alignment using the exact canonical decoder boundary + tokenizer.
  const tokens = tokenize(extractDispatchBody(dispatchText));
  for (const [pos, expectedWord] of slotMap.entries()) {
    if (pos >= tokens.length || tokens[pos] !== expectedWord) {
      throw new Error("Internal encoder slot alignment check failed.");
    }
  }

  return {
    dispatchText,
    bucketSize: envelope.preamble.bucketSize,
    carrierId: envelope.preamble.carrierId,
    preamblePositions: prePos,
    payloadPositions: payPos,
    totalTokens: tokens.length,
    version: envelope.preamble.version,
  };
}

/**
 * Extract, authenticate, and decrypt a Sebald 2.0 dispatch (0x21 or 0x20).
 *
 * Pre-KDF parameter validation runs strictly before ``kdfProvider.deriveRootKey``.
 * All verification, pad-bit, truncation, and lookup failures throw the identical
 * ``SebaldVerificationError("Verification failed.")``.
 */
export async function decodeDispatch(
  text: string,
  passphrase: string,
): Promise<DecodedPayload> {
  validatePassphrase(passphrase);

  const tokens = tokenize(extractDispatchBody(text));
  const prePos = preamblePositions();
  if (tokens.length <= prePos[prePos.length - 1]!) {
    throw new SebaldVerificationError();
  }

  // Pre-KDF dual-version allowlist gate (Argon2id MUST NOT be called if this fails).
  const preamble = await resolvePreamblePreKdf(
    prePos.map((pos) => tokens[pos]!),
  );

  const rootKey = await kdfProvider.deriveRootKey(
    passphrase,
    preamble.salt,
    preamble.kdfProfile,
  );
  const keys = await expandSubkeys(rootKey);

  const wLen = wireFrameSize(preamble.bucketSize);
  const [paySlotCount] = slotsForBytes(wLen);
  const payPos = await payloadPositions(
    keys.strideKey,
    paySlotCount,
    prePos[prePos.length - 1]!,
  );

  if (tokens.length <= payPos[payPos.length - 1]!) {
    throw new SebaldVerificationError();
  }

  const baseWords =
    preamble.version === PROTOCOL_VERSION_V2
      ? await loadLexiconV2()
      : await loadLexicon();
  const { inverse: permMap } = await permuteLexicon(keys.lexPermKey, baseWords);
  const paySlots: number[] = [];
  for (const pos of payPos) {
    const idx = permMap.get(tokens[pos]!);
    if (idx === undefined) {
      throw new SebaldVerificationError();
    }
    paySlots.push(idx);
  }

  const wireFrame = unpackSlotsToBytes(paySlots, wLen);
  return decryptFrame(preamble, wireFrame, keys.encKey);
}

/**
 * Compute exact Unicode code-point ``[start, end)`` spans inside ``dispatchText``.
 *
 * Matches Python ``sebald_web.app.compute_highlight_spans()`` 1:1.
 */
export function computeHighlightSpans(
  dispatchText: string,
  preamblePos: readonly number[],
  payloadPos: readonly number[],
): HighlightSpan[] {
  const lines = dispatchText.match(/[^\r\n]*(?:\r\n|\r|\n|$)/g) ?? [dispatchText];
  const nonEmptyTail =
    lines.length > 0 && lines[lines.length - 1] === ""
      ? lines.slice(0, -1)
      : lines;

  const startIndices: number[] = [];
  const endIndices: number[] = [];
  for (let idx = 0; idx < nonEmptyTail.length; idx++) {
    const rawLine = nonEmptyTail[idx]!.replace(/\r\n$|\r$|\n$/, "");
    const probe = translateDashes(normalizeCoverText(rawLine));
    if (BODY_START_RE.test(probe)) {
      startIndices.push(idx);
    }
    if (BODY_END_RE.test(probe)) {
      endIndices.push(idx);
    }
  }

  let bodyStart = 0;
  let bodySlice = dispatchText;
  if (
    startIndices.length === 1 &&
    endIndices.length === 1 &&
    endIndices[0]! > startIndices[0]!
  ) {
    let startCpOffset = 0;
    for (let i = 0; i < startIndices[0]! + 1; i++) {
      startCpOffset += Array.from(nonEmptyTail[i]!).length;
    }
    let endCpOffset = 0;
    for (let i = 0; i < endIndices[0]!; i++) {
      endCpOffset += Array.from(nonEmptyTail[i]!).length;
    }
    bodyStart = startCpOffset;
    bodySlice = Array.from(dispatchText)
      .slice(startCpOffset, endCpOffset)
      .join("");
  }

  const tokenSpans = tokenizeWithSpans(bodySlice);
  const highlights: HighlightSpan[] = [];
  for (const pos of preamblePos) {
    const span = tokenSpans[pos]!;
    highlights.push({
      start: bodyStart + span.start,
      end: bodyStart + span.end,
      kind: "preamble",
    });
  }
  for (const pos of payloadPos) {
    const span = tokenSpans[pos]!;
    highlights.push({
      start: bodyStart + span.start,
      end: bodyStart + span.end,
      kind: "payload",
    });
  }

  highlights.sort((a, b) => a.start - b.start);
  return highlights;
}

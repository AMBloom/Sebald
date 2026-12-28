/**
 * Versioned, integrity-verified 2,048-word ASCII lexicon and permutation.
 *
 * Sourced directly from ``src/sebald_core/data/lexicon_v1.txt`` via Vite alias
 * (single source of truth, zero duplication or drift).
 */

import rawLexicon from "@sebald/lexicon_v1.txt?raw";
import rawLexiconV2 from "@sebald/lexicon_v2_nouns.txt?raw";

import { hmacSha256WithKey, importHmacKey } from "./crypto";
import { ConfigError } from "./errors";

export const LEXICON_SIZE = 2048;
export const LEXICON_VERSION = "v1";
export const LEXICON_FILENAME = "lexicon_v1.txt";
export const LEXICON_V1_SHA256 =
  "a629cb8fbafed3b0177c7c77b01d203f767d902c28c4b11c87c52cd3de20b74a";

export const LEXICON_V2_VERSION = "v2";
export const LEXICON_V2_FILENAME = "lexicon_v2_nouns.txt";
export const LEXICON_V2_SHA256 =
  "f0f19632da2bb06e0ae4ac2911c36af500f4b7f08b77cf2e679faac43e88d73f";

const _WORD_RE = /^[a-z]+$/;
const _asciiEncoder = new TextEncoder();

let _cachedWords: readonly string[] | null = null;
let _cachedIndexMap: ReadonlyMap<string, number> | null = null;
let _cachedWordsV2: readonly string[] | null = null;
let _cachedIndexMapV2: ReadonlyMap<string, number> | null = null;

/** Constant-time string comparison via bitwise XOR loop (matches hmac.compare_digest). */
export function constantTimeEqualHex(a: string, b: string): boolean {
  if (a.length !== b.length) {
    return false;
  }
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

/** Compute canonical SHA-256 hex digest over LF-joined ASCII lexicon words. */
export async function computeLexiconSha256(
  words: readonly string[],
): Promise<string> {
  const bytes = _asciiEncoder.encode(words.join("\n"));
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  let hex = "";
  for (let i = 0; i < digest.length; i++) {
    hex += digest[i]!.toString(16).padStart(2, "0");
  }
  return hex;
}

/** Verify word count, ASCII regex, uniqueness, sorted order, and SHA-256 digest. */
export async function verifyLexiconWords(
  words: readonly string[],
  expectedSha256: string = LEXICON_V1_SHA256,
): Promise<void> {
  if (words.length !== LEXICON_SIZE) {
    throw new ConfigError(
      `Lexicon must contain exactly ${LEXICON_SIZE} words; got ${words.length}.`,
    );
  }
  const unique = new Set(words);
  if (unique.size !== LEXICON_SIZE) {
    throw new ConfigError("Lexicon contains duplicate entries.");
  }
  for (let i = 1; i < words.length; i++) {
    if (words[i - 1]! >= words[i]!) {
      throw new ConfigError("Lexicon must be sorted in ascending ASCII order.");
    }
  }
  for (const word of words) {
    if (!_WORD_RE.test(word)) {
      throw new ConfigError(
        "Lexicon contains an invalid non-lowercase-ASCII token.",
      );
    }
  }

  const digest = await computeLexiconSha256(words);
  if (!constantTimeEqualHex(digest, expectedSha256)) {
    throw new ConfigError("Lexicon SHA-256 checksum mismatch.");
  }
}

/** Load and integrity-verify the bundled 2,048-word canonical lexicon (memoized). */
export async function loadLexicon(): Promise<readonly string[]> {
  if (_cachedWords !== null) {
    return _cachedWords;
  }

  const words = rawLexicon
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line !== "");
  await verifyLexiconWords(words);
  _cachedWords = Object.freeze(words);
  return _cachedWords;
}

/** Return cached ``word -> index`` lookup map for the canonical lexicon. */
export async function canonicalIndexMap(): Promise<ReadonlyMap<string, number>> {
  if (_cachedIndexMap !== null) {
    return _cachedIndexMap;
  }

  const words = await loadLexicon();
  const map = new Map<string, number>();
  for (let i = 0; i < words.length; i++) {
    map.set(words[i]!, i);
  }
  _cachedIndexMap = map;
  return _cachedIndexMap;
}

/** Load and integrity-verify the bundled 2,048-word singular-noun lexicon v2 (memoized). */
export async function loadLexiconV2(): Promise<readonly string[]> {
  if (_cachedWordsV2 !== null) {
    return _cachedWordsV2;
  }

  const words = rawLexiconV2
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line !== "");
  await verifyLexiconWords(words, LEXICON_V2_SHA256);
  _cachedWordsV2 = Object.freeze(words);
  return _cachedWordsV2;
}

/** Return cached ``word -> index`` lookup map for the v2 singular-noun lexicon. */
export async function canonicalIndexMapV2(): Promise<
  ReadonlyMap<string, number>
> {
  if (_cachedIndexMapV2 !== null) {
    return _cachedIndexMapV2;
  }

  const words = await loadLexiconV2();
  const map = new Map<string, number>();
  for (let i = 0; i < words.length; i++) {
    map.set(words[i]!, i);
  }
  _cachedIndexMapV2 = map;
  return _cachedIndexMapV2;
}

/** Deterministic byte stream backed by ``HMAC-SHA256(key, uint32_be(counter))``. */
class HmacByteStream {
  private readonly _cryptoKey: CryptoKey;
  private _counter = 0;
  private _buf: number[] = [];
  private _pos = 0;

  constructor(cryptoKey: CryptoKey) {
    this._cryptoKey = cryptoKey;
  }

  private async _refill(): Promise<void> {
    const msg = new Uint8Array(4);
    new DataView(msg.buffer).setUint32(0, this._counter, false);
    this._counter += 1;
    const block = await hmacSha256WithKey(this._cryptoKey, msg);
    if (this._pos > 0) {
      this._buf = this._buf.slice(this._pos);
      this._pos = 0;
    }
    for (let i = 0; i < block.length; i++) {
      this._buf.push(block[i]!);
    }
  }

  private async _readUint16Be(): Promise<number> {
    while (this._buf.length - this._pos < 2) {
      await this._refill();
    }
    const hi = this._buf[this._pos]!;
    const lo = this._buf[this._pos + 1]!;
    this._pos += 2;
    return (hi << 8) | lo;
  }

  /** Uniformly sample ``[0, bound)`` via rejection sampling (zero modulo bias). */
  async randbelow(bound: number): Promise<number> {
    if (bound <= 1) {
      return 0;
    }
    const limit = Math.floor(65536 / bound) * bound;
    while (true) {
      const sample = await this._readUint16Be();
      if (sample < limit) {
        return sample % bound;
      }
    }
  }
}

/**
 * Deterministically Fisher-Yates shuffle the 2,048-word lexicon.
 *
 * Matches Python ``sebald_core.lexicon.permute_lexicon()`` byte-for-byte.
 */
export async function permuteLexicon(
  lexPermKey: Uint8Array,
  words?: readonly string[],
): Promise<{
  readonly permuted: readonly string[];
  readonly inverse: ReadonlyMap<string, number>;
}> {
  const base = words ?? (await loadLexicon());
  const items = Array.from(base);
  const cryptoKey = await importHmacKey(lexPermKey);
  const stream = new HmacByteStream(cryptoKey);

  for (let i = items.length - 1; i > 0; i--) {
    const j = await stream.randbelow(i + 1);
    const tmp = items[i]!;
    items[i] = items[j]!;
    items[j] = tmp;
  }

  const inverse = new Map<string, number>();
  for (let idx = 0; idx < items.length; idx++) {
    inverse.set(items[idx]!, idx);
  }
  return { permuted: Object.freeze(items), inverse };
}

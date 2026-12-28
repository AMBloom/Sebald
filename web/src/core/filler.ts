/**
 * Neutral Sprint 1 archival prose generator (carrier_id = 0x00).
 *
 * Every filler word is strictly alphabetic ASCII (``^[A-Za-z]+$``) with zero
 * contractions, zero apostrophes, zero hyphens, and zero abbreviations so filler
 * never shifts a codeword slot index.
 */

import {
  type CarrierGrammarSpec,
  DECOY_SLOT,
  bt,
  ct,
  renderGrammaticalProse,
  validateGrammarSpec,
} from "./grammar";

const _ALPHA_WORD_RE = /^[A-Za-z]+$/;

const _ARCHIVAL_CLAUSES: readonly (readonly string[])[] = [
  ["the", "ledger", "remained", "beside", "the", "east", "window", "throughout", "the", "quiet", "morning", "inspection"],
  ["clerks", "recorded", "each", "numbered", "folder", "in", "slate", "ink", "before", "locking", "the", "upper", "drawer"],
  ["a", "faint", "barometric", "shift", "crossed", "the", "harbor", "basin", "during", "the", "afternoon", "watch"],
  ["the", "catalog", "committee", "reviewed", "duplicate", "receipts", "under", "dim", "brass", "lamps", "near", "closing", "hour"],
  ["several", "canvas", "folios", "awaited", "indexing", "along", "the", "north", "gallery", "shelving"],
  ["correspondence", "from", "the", "maritime", "office", "arrived", "sealed", "inside", "unbleached", "linen", "envelopes"],
  ["observatory", "staff", "noted", "clear", "visibility", "above", "the", "ridge", "after", "the", "evening", "fog", "lifted"],
  ["the", "archivist", "folded", "the", "carbon", "copy", "neatly", "and", "placed", "it", "within", "the", "chronological", "binder"],
  ["brass", "instruments", "were", "calibrated", "against", "the", "standard", "pendulum", "clock", "before", "dusk"],
  ["minutes", "of", "the", "quarterly", "audit", "noted", "minor", "margin", "revisions", "in", "volume", "four"],
  ["lantern", "oil", "levels", "and", "timber", "stores", "matched", "the", "previous", "season", "inventory", "without", "discrepancy"],
  ["an", "unsigned", "memorandum", "requested", "fresh", "blotting", "paper", "for", "the", "reading", "desk"],
  ["damp", "salt", "air", "drifted", "through", "the", "corridor", "whenever", "the", "courtyard", "transom", "remained", "ajar"],
  ["caretakers", "swept", "the", "granite", "steps", "and", "checked", "the", "iron", "grating", "along", "the", "cellar", "wall"],
  ["old", "survey", "charts", "lay", "flat", "beneath", "glass", "weights", "to", "prevent", "the", "edges", "from", "curling"],
  ["the", "night", "custodian", "signed", "the", "boiler", "register", "and", "verified", "both", "corridor", "latches"],
  ["spare", "pencils", "twine", "and", "gummed", "labels", "were", "stacked", "inside", "the", "utility", "cabinet"],
  ["rainwater", "tapped", "softly", "against", "the", "skylight", "while", "the", "stenographer", "sorted", "outgoing", "parcels"],
  ["wooden", "drawers", "swelled", "slightly", "in", "november", "requiring", "careful", "waxing", "along", "each", "runner"],
  ["the", "registrar", "confirmed", "that", "every", "annex", "entry", "bore", "an", "audible", "stamp", "and", "page", "reference"],
];

const _OPENING_SEEDS: readonly (readonly string[])[] = [
  ["during", "the", "late", "autumn", "review"],
  ["after", "the", "morning", "mail", "arrived"],
  ["within", "the", "west", "archive", "annex"],
  ["before", "the", "evening", "bell", "settled"],
  ["under", "routine", "ledger", "inspection", "rules"],
];

for (const group of [..._ARCHIVAL_CLAUSES, ..._OPENING_SEEDS]) {
  for (const word of group) {
    if (!_ALPHA_WORD_RE.test(word)) {
      throw new Error(`Non-alphabetic filler word detected: ${word}`);
    }
  }
}

/** Minimal RNG interface used by prose fillers and carriers. */
export interface FillerRng {
  randint(minInclusive: number, maxInclusive: number): number;
  choice<T>(items: readonly T[]): T;
  random(): number;
  shuffle<T>(items: T[]): void;
}

/** Bias-free CSPRNG-backed integer sampler using ``crypto.getRandomValues``. */
export function csprngRandInt(minInclusive: number, maxInclusive: number): number {
  const span = maxInclusive - minInclusive + 1;
  if (span <= 1) {
    return minInclusive;
  }
  const limit = Math.floor(0x1_0000_0000 / span) * span;
  const buf = new Uint32Array(1);
  while (true) {
    crypto.getRandomValues(buf);
    const val = buf[0]!;
    if (val < limit) {
      return minInclusive + (val % span);
    }
  }
}

/** CSPRNG-backed uniform float in ``[0, 1)`` using 53 bits from ``crypto.getRandomValues``. */
export function csprngRandom(): number {
  const buf = new Uint32Array(2);
  crypto.getRandomValues(buf);
  const hi = buf[0]! >>> 5; // 27 bits
  const lo = buf[1]! >>> 6; // 26 bits
  return (hi * 67108864 + lo) / 9007199254740992;
}

/** In-place Fisher-Yates shuffle backed strictly by ``csprngRandInt``. */
export function csprngShuffle<T>(items: T[]): void {
  for (let i = items.length - 1; i > 0; i--) {
    const j = csprngRandInt(0, i);
    const tmp = items[i]!;
    items[i] = items[j]!;
    items[j] = tmp;
  }
}

export const defaultCsprngRng: FillerRng = {
  randint: csprngRandInt,
  choice<T>(items: readonly T[]): T {
    if (items.length === 0) {
      throw new Error("Cannot choose from an empty array.");
    }
    return items[csprngRandInt(0, items.length - 1)]!;
  },
  random: csprngRandom,
  shuffle: csprngShuffle,
};

/** Weave exact codeword tokens from ``slotMap`` into neutral archival prose. */
export function renderNeutralProse(
  slotMap: ReadonlyMap<number, string>,
  rng: FillerRng = defaultCsprngRng,
): string {
  if (slotMap.size === 0) {
    throw new Error("slotMap must not be empty.");
  }

  let lastSlot = -1;
  for (const pos of slotMap.keys()) {
    if (pos > lastSlot) {
      lastSlot = pos;
    }
  }

  const trailingWords = rng.randint(4, 8);
  const totalWords = lastSlot + 1 + trailingWords;

  const stream: string[] = [...rng.choice(_OPENING_SEEDS)];
  while (stream.length < totalWords) {
    stream.push(...rng.choice(_ARCHIVAL_CLAUSES));
  }
  const words = stream.slice(0, totalWords);

  for (const [pos, codeword] of slotMap.entries()) {
    words[pos] = codeword;
  }

  const sentences: string[] = [];
  let idx = 0;
  while (idx < words.length) {
    const remaining = words.length - idx;
    let chunk: string[];
    if (remaining <= 22) {
      chunk = words.slice(idx);
      idx = words.length;
    } else {
      const length = rng.randint(14, 21);
      chunk = words.slice(idx, idx + length);
      idx += length;
    }

    const first = chunk[0]!;
    const formatted: string[] = [
      first.slice(0, 1).toUpperCase() + first.slice(1).toLowerCase(),
    ];
    const commaPos = chunk.length >= 12 ? rng.randint(5, 8) : -1;
    for (let offset = 1; offset < chunk.length; offset++) {
      if (offset === commaPos) {
        formatted[formatted.length - 1] = formatted[formatted.length - 1]! + ",";
      }
      formatted.push(chunk[offset]!);
    }
    sentences.push(formatted.join(" ") + ".");
  }

  const paragraphs: string[] = [];
  let pIdx = 0;
  while (pIdx < sentences.length) {
    const pLen = rng.randint(4, 5);
    paragraphs.push(sentences.slice(pIdx, pIdx + pLen).join(" "));
    pIdx += pLen;
  }

  return paragraphs.join("\n\n");
}

const D = DECOY_SLOT;

export const NEUTRAL_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x00,
  slug: "neutral",
  openings: Object.freeze([
    bt(["within", "the", D, "sat", "this"]),
    bt(["beside", "our", D, "lay", "that"]),
    bt(["beneath", "each", D, "rested", "the"]),
    bt(["near", "their", D, "stood", "one"]),
    bt(["inside", "that", D, "remained", "our"]),
    bt(["along", "this", D, "waited", "every"]),
    bt(["above", "one", D, "hung", "their"]),
    bt(["behind", "every", D, "settled", "the"]),
    bt(["across", "the", D, "appeared", "this"]),
    bt(["under", "our", D, "appeared", "each"]),
    bt(["toward", "their", D, "settled", "that"]),
    bt(["against", "the", D, "leaned", "one"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["beside", "the"]),
      bt(["beneath", "this"]),
      bt(["within", "that"]),
      bt(["inside", "each"]),
      bt(["near", "our"]),
      bt(["above", "their"]),
      bt(["behind", "one"]),
      bt(["bearing", "every"]),
      bt(["holding", "the"]),
      bt(["marking", "this"]),
      bt(["facing", "that"]),
      bt(["beyond", "each"]),
      bt(["under", "our"]),
      bt(["across", "the"]),
    ]),
    3: Object.freeze([
      bt(["quietly", "beside", "the"]),
      bt(["resting", "beneath", "this"]),
      bt(["sealed", "within", "that"]),
      bt(["folded", "inside", "each"]),
      bt(["placed", "near", "our"]),
      bt(["logged", "above", "their"]),
      bt(["kept", "behind", "one"]),
      bt(["stored", "under", "every"]),
      bt(["softly", "facing", "the"]),
      bt(["neatly", "marking", "this"]),
      bt(["clerks", "inspected", "the"], { startsSentence: true }),
      bt(["staff", "indexed", "this"], { startsSentence: true }),
      bt(["records", "noted", "each"], { startsSentence: true }),
      bt(["keepers", "examined", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "held", "this"], { startsSentence: true }),
      bt(["this", D, "matched", "our"], { startsSentence: true }),
      bt(["that", D, "bore", "each"], { startsSentence: true }),
      bt(["each", D, "marked", "the"], { startsSentence: true }),
      bt(["one", D, "framed", "their"], { startsSentence: true }),
      bt(["our", D, "kept", "every"], { startsSentence: true }),
      bt(["their", D, "faced", "that"], { startsSentence: true }),
      bt(["no", D, "obscured", "one"], { startsSentence: true }),
      bt(["and", "clerks", "logged", "the"], { commaAfterPrev: true }),
      bt(["while", "staff", "checked", "this"], { commaAfterPrev: true }),
      bt(["yet", "keepers", "held", "each"], { commaAfterPrev: true }),
      bt(["though", "entries", "cited", "our"], { commaAfterPrev: true }),
      bt(["neatly", "arranged", "beside", "that"]),
      bt(["carefully", "filed", "within", "every"]),
      bt(["plainly", "listed", "beneath", "one"]),
      bt(["quietly", "cataloged", "near", "their"]),
    ]),
    5: Object.freeze([
      bt(["while", "the", D, "held", "this"], { commaAfterPrev: true }),
      bt(["and", "that", D, "marked", "each"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "kept", "the"], { commaAfterPrev: true }),
      bt(["though", "each", D, "bore", "one"], { commaAfterPrev: true }),
      bt(["before", "their", D, "faced", "that"], { commaAfterPrev: true }),
      bt(["once", "this", D, "matched", "our"], { commaAfterPrev: true }),
      bt(["where", "one", D, "framed", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "crossed", "the"], { commaAfterPrev: true }),
      bt(["as", "the", D, "bordered", "their"], { commaAfterPrev: true }),
      bt(["since", "no", D, "replaced", "this"], { commaAfterPrev: true }),
      bt(["when", "our", D, "revealed", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "shifted", "one"], { commaAfterPrev: true }),
      bt(["beside", "the", D, "stood", "our"], { startsSentence: true }),
      bt(["within", "this", D, "lay", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "rested", "each"], { startsSentence: true }),
      bt(["near", "each", D, "waited", "one"], { startsSentence: true }),
      bt(["inside", "our", D, "sat", "their"], { startsSentence: true }),
      bt(["behind", "their", D, "leaned", "every"], { startsSentence: true }),
      bt(["along", "one", D, "appeared", "that"], { startsSentence: true }),
      bt(["above", "every", D, "hung", "this"], { startsSentence: true }),
      bt(["the", D, "quietly", "marked", "the"], { startsSentence: true }),
      bt(["that", D, "plainly", "held", "our"], { startsSentence: true }),
      bt(["this", D, "briefly", "framed", "each"], { startsSentence: true }),
      bt(["each", D, "cleanly", "matched", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "remained", "beside", "this"], { commaAfterPrev: true }),
      bt(["while", "each", D, "waited", "near", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "rested", "within", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "sat", "beneath", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "stood", "inside", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "leaned", "against", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "lay", "under", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "settled", "above", "each"], { commaAfterPrev: true }),
      bt(["each", D, "awaited", "review", "near", "the"], { startsSentence: true }),
      bt(["our", D, "bore", "tallies", "beside", "this"], { startsSentence: true }),
      bt(["that", D, "held", "entries", "within", "that"], { startsSentence: true }),
      bt(["this", D, "needed", "stamps", "beneath", "each"], { startsSentence: true }),
      bt(["within", "that", D, "clerks", "filed", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "staff", "logged", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "one", D, "keepers", "kept", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "their", D, "readers", "found", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "each", D, "notes", "cited", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["inside", "our", D, "records", "listed", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "rested", "quietly", "beside", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "remained", "sealed", "within", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "waited", "patiently", "near", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "lay", "flat", "beneath", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "settled", "cleanly", "inside", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "stood", "upright", "behind", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "hung", "lightly", "above", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "sat", "dry", "under", "each"], { commaAfterPrev: true }),
      bt(["within", "our", D, "clerks", "quietly", "filed", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "staff", "neatly", "logged", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "that", D, "keepers", "safely", "kept", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["inside", "each", D, "readers", "briefly", "noted", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "their", D, "officers", "duly", "placed", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "one", D, "hands", "calmly", "set", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "the", D, "watches", "clearly", "marked", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["under", "every", D, "teams", "plainly", "listed", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "bordered", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "flanked", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "framed", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "covered", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "marked", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "shielded", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "inside", "one", D, "guided", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "settled", "our", D, "matched", "each"], { startsSentence: true }),
      bt(["beside", "this", D, "and", "our", D, "stood", "the"], { startsSentence: true }),
      bt(["within", "that", D, "and", "each", D, "lay", "this"], { startsSentence: true }),
      bt(["beneath", "our", D, "near", "their", D, "rested", "that"], { startsSentence: true }),
      bt(["inside", "one", D, "above", "every", D, "waited", "our"], { startsSentence: true }),
      bt(["behind", "their", D, "below", "this", D, "leaned", "their"], { startsSentence: true }),
      bt(["near", "every", D, "and", "one", D, "sat", "one"], { startsSentence: true }),
      bt(["above", "the", D, "beyond", "that", D, "hung", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["inside", "our", "quiet", "chronological", "ledger"]),
    ct(["beneath", "dry", "brass", "glass", "weights"]),
    ct(["beside", "the", "north", "archive", "window"]),
    ct(["without", "further", "archival", "notation", "overnight"]),
    ct(["until", "the", "quiet", "morning", "check"]),
    ct(["along", "each", "numbered", "gallery", "shelf"]),
    ct(["clerks", "closed", "the", "chronological", "binder"], { startsSentence: true }),
    ct(["the", D, "remained", "silent", "until", "dusk"], { startsSentence: true }),
    ct(["our", D, "awaited", "morning", "inspection"], { startsSentence: true }),
    ct(["no", D, "required", "further", "revision"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(NEUTRAL_GRAMMAR_V2);

/** Render neutral archival prose (0x00) using the 0x21 bridge grammar. */
export function renderNeutralProseV2(
  slotMap: ReadonlyMap<number, string>,
  decoyNouns: readonly string[],
  rng: FillerRng = defaultCsprngRng,
): string {
  return renderGrammaticalProse(slotMap, NEUTRAL_GRAMMAR_V2, decoyNouns, rng);
}

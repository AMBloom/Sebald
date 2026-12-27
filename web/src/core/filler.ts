/**
 * Neutral Sprint 1 archival prose generator (carrier_id = 0x00).
 *
 * Every filler word is strictly alphabetic ASCII (``^[A-Za-z]+$``) with zero
 * contractions, zero apostrophes, zero hyphens, and zero abbreviations so filler
 * never shifts a codeword slot index.
 */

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

export const defaultCsprngRng: FillerRng = {
  randint: csprngRandInt,
  choice<T>(items: readonly T[]): T {
    if (items.length === 0) {
      throw new Error("Cannot choose from an empty array.");
    }
    return items[csprngRandInt(0, items.length - 1)]!;
  },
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

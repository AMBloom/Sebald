/** Carrier protocol, shared word-slot weaving, and body boundary framing. */

import { type FillerRng, defaultCsprngRng } from "../core/filler";
import { BODY_END_MARKER, BODY_START_MARKER } from "../core/tokenize";

const _ALPHA_WORD_RE = /^[A-Za-z]+$/;

export type { FillerRng as CarrierRng };

/** Metadata exposed by every registered Sebald 2.0 carrier. */
export interface CarrierInfo {
  readonly carrierId: number;
  readonly slug: string;
  readonly name: string;
  readonly description: string;
  readonly aestheticTags: readonly string[];
  readonly requiresCoverText: boolean;
  readonly protocolVersion: number;
}

/** Interface implemented by every Sebald 2.0 media-format carrier. */
export interface Carrier {
  readonly info: CarrierInfo;
  render(
    slotMap: ReadonlyMap<number, string>,
    options?: {
      coverText?: string | null;
      rng?: FillerRng;
      version?: number;
      decoyNouns?: readonly string[];
    },
  ): string;
}

/** Ensure every curated filler token is strictly alphabetic ASCII (``^[A-Za-z]+$``). */
export function validateWordPool(
  ...groups: readonly (readonly (readonly string[])[])[]
): void {
  for (const group of groups) {
    for (const clause of group) {
      for (const word of clause) {
        if (!_ALPHA_WORD_RE.test(word)) {
          throw new Error(`Non-alphabetic filler word detected: ${word}`);
        }
      }
    }
  }
}

/** Generate filler tokens and overlay ``slotMap`` codewords at exact 0-based indices. */
export function weaveTokens(
  slotMap: ReadonlyMap<number, string>,
  openingSeeds: readonly (readonly string[])[],
  clauses: readonly (readonly string[])[],
  rng: FillerRng = defaultCsprngRng,
): string[] {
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

  const stream: string[] = [...rng.choice(openingSeeds)];
  while (stream.length < totalWords) {
    stream.push(...rng.choice(clauses));
  }
  const words = stream.slice(0, totalWords);

  for (const [pos, codeword] of slotMap.entries()) {
    words[pos] = codeword;
  }
  return words;
}

/** Format a flat word list into punctuated sentences and paragraphs without altering token count. */
export function formatProseParagraphs(
  words: readonly string[],
  options?: {
    rng?: FillerRng;
    sentenceRange?: readonly [number, number];
    paragraphRange?: readonly [number, number];
  },
): string {
  if (words.length === 0) {
    return "";
  }

  const rng = options?.rng ?? defaultCsprngRng;
  const [minSent, maxSent] = options?.sentenceRange ?? [13, 20];
  const [minPara, maxPara] = options?.paragraphRange ?? [3, 5];

  const sentences: string[] = [];
  let idx = 0;
  while (idx < words.length) {
    const remaining = words.length - idx;
    let chunk: readonly string[];
    if (remaining <= maxSent + 1) {
      chunk = words.slice(idx);
      idx = words.length;
    } else {
      const length = rng.randint(minSent, maxSent);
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
    const pLen = rng.randint(minPara, maxPara);
    paragraphs.push(sentences.slice(pIdx, pIdx + pLen).join(" "));
    pIdx += pLen;
  }

  return paragraphs.join("\n\n");
}

/** Wrap ``bodyText`` strictly between canonical markers with chrome outside. */
export function frameDocument(
  headerLines: readonly string[],
  bodyText: string,
  footerLines: readonly string[],
): string {
  const parts: string[] = [];
  if (headerLines.length > 0) {
    parts.push(headerLines.join("\n"));
    parts.push("");
  }
  parts.push(BODY_START_MARKER);
  parts.push(bodyText);
  parts.push(BODY_END_MARKER);
  if (footerLines.length > 0) {
    parts.push("");
    parts.push(footerLines.join("\n"));
  }
  return parts.join("\n");
}

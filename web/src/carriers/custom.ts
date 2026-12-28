/** Carrier 0xFE — Custom Cover Mode (unframed, span-preserving user prose weaver). */

import {
  CARRIER_CUSTOM_COVER,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
} from "../core/crypto";
import { BudgetError, ConfigError } from "../core/errors";
import { type FillerRng } from "../core/filler";
import { normalizeCoverText, tokenizeWithSpans } from "../core/tokenize";
import { type Carrier, type CarrierInfo } from "./base";

/** Preserve leading capitalization or ALL-CAPS style from the replaced token. */
function _applyCaseStyle(original: string, codeword: string): string {
  const cps = Array.from(original);
  const isAllUpper =
    cps.length > 1 &&
    original === original.toUpperCase() &&
    original !== original.toLowerCase();
  if (isAllUpper) {
    return codeword.toUpperCase();
  }
  const first = cps[0] ?? "";
  if (first !== "" && first === first.toUpperCase() && first !== first.toLowerCase()) {
    return codeword.slice(0, 1).toUpperCase() + codeword.slice(1).toLowerCase();
  }
  return codeword;
}

/** User-supplied custom cover text weaver (``0xFE``). */
export class CustomCoverCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_CUSTOM_COVER,
    slug: "custom",
    name: "Custom Cover Mode",
    description:
      "Preserves user prose via wire version 0x20 positional weaving over lexicon_v1 (not 0x21 grammatical blending).",
    aestheticTags: Object.freeze([
      "custom",
      "bring-your-own",
      "unframed",
      "wire-0x20",
    ]),
    requiresCoverText: true,
    protocolVersion: PROTOCOL_VERSION_V1,
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: {
      coverText?: string | null;
      rng?: FillerRng;
      version?: number;
      decoyNouns?: readonly string[];
    },
  ): string {
    if (options?.version === PROTOCOL_VERSION_V2) {
      throw new ConfigError(
        "Custom cover mode (0xFE) is restricted to wire version 0x20 positional weaving.",
      );
    }
    const coverText = options?.coverText;
    if (coverText === undefined || coverText === null) {
      throw new ConfigError(
        "Custom cover mode (0xFE) requires cover text (--cover-file).",
      );
    }
    if (slotMap.size === 0) {
      throw new Error("slotMap must not be empty.");
    }

    const cleaned = normalizeCoverText(coverText);
    const spans = tokenizeWithSpans(cleaned);

    let maxPos = -1;
    for (const pos of slotMap.keys()) {
      if (pos > maxPos) {
        maxPos = pos;
      }
    }
    const requiredWords = maxPos + 1;
    const availableWords = spans.length;
    if (availableWords < requiredWords) {
      const shortfall = requiredWords - availableWords;
      throw new BudgetError(
        `Custom cover text is too short: available_words=${availableWords}, required_words=${requiredWords} (need ${shortfall} more words).`,
      );
    }

    const outCps = Array.from(cleaned);
    const positions = Array.from(slotMap.keys()).sort((a, b) => b - a);
    for (const pos of positions) {
      const span = spans[pos]!;
      const original = outCps.slice(span.start, span.end).join("");
      const replacement = _applyCaseStyle(original, slotMap.get(pos)!);
      outCps.splice(span.start, span.end - span.start, ...Array.from(replacement));
    }
    return outCps.join("");
  }
}

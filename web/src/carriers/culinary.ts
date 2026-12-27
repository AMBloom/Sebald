/** Carrier 0x04 — Culinary Notice / Recipe Card (formal household instruction sheet). */

import { CARRIER_CULINARY } from "../core/crypto";
import { type FillerRng, defaultCsprngRng } from "../core/filler";
import {
  type Carrier,
  type CarrierInfo,
  formatProseParagraphs,
  frameDocument,
  validateWordPool,
  weaveTokens,
} from "./base";

const _OPENING_SEEDS: readonly (readonly string[])[] = [
  ["before", "lighting", "the", "iron", "range"],
  ["inspect", "every", "pantry", "tin", "carefully"],
  ["using", "clean", "linen", "towels", "dry"],
  ["measure", "the", "cellar", "stock", "beforehand"],
  ["place", "the", "heavy", "skillet", "quietly"],
];

const _CLAUSES: readonly (readonly string[])[] = [
  ["warm", "the", "stoneware", "platter", "beside", "the", "oven", "door", "while", "the", "clear", "broth", "simmers", "gently"],
  ["bruise", "fresh", "rosemary", "sprigs", "with", "the", "flat", "blade", "and", "steep", "them", "inside", "covered", "earthenware"],
  ["coarse", "gray", "salt", "and", "whole", "peppercorns", "should", "be", "ground", "only", "moments", "prior", "to", "service"],
  ["skim", "the", "copper", "saucepan", "patiently", "with", "a", "slotted", "spoon", "until", "the", "surface", "turns", "glossy"],
  ["store", "unbleached", "flour", "and", "dried", "bay", "leaves", "away", "from", "direct", "window", "light", "and", "damp"],
  ["allow", "the", "shallots", "to", "soften", "slowly", "in", "pale", "butter", "without", "browning", "along", "the", "outer", "edges"],
  ["cool", "the", "tart", "crust", "upon", "a", "wire", "rack", "before", "brushing", "the", "rim", "with", "beaten", "egg"],
  ["the", "household", "steward", "prefers", "plain", "parsley", "and", "lemon", "zest", "over", "heavier", "winter", "garnishes"],
  ["label", "every", "preserved", "jar", "in", "neat", "ink", "recording", "both", "orchard", "lot", "and", "cellar", "shelf"],
  ["fold", "the", "whipped", "cream", "deliberately", "until", "no", "streak", "remains", "inside", "the", "ceramic", "mixing", "bowl"],
  ["do", "not", "crowd", "the", "roasting", "pan", "lest", "steam", "spoil", "the", "crispness", "of", "the", "root", "vegetables"],
  ["serve", "the", "broth", "in", "preheated", "bowls", "accompanied", "by", "thin", "slices", "of", "toasted", "rye", "bread"],
  ["wipe", "down", "the", "walnut", "chopping", "board", "with", "warm", "vinegar", "and", "store", "it", "upright", "overnight"],
  ["return", "this", "instruction", "card", "to", "the", "enamel", "tin", "box", "upon", "completing", "the", "evening", "service"],
];

validateWordPool(_OPENING_SEEDS, _CLAUSES);

const _HEADER_LINES: readonly string[] = [
  "V.F.D. // PANTRY & CULINARY NOTICE",
  "CARD: Household Provisioning Sheet",
  "STORAGE: Cool stone cellar, upper rack",
];

const _FOOTER_LINES: readonly string[] = [
  "Serve promptly on warmed stoneware; retain card inside tin box.",
];

export class CulinaryCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_CULINARY,
    slug: "culinary",
    name: "Culinary Notice / Recipe Card",
    description:
      "Oddly formal household provisioning sheet and pantry instruction card.",
    aestheticTags: Object.freeze(["culinary", "pantry", "recipe-card"]),
    requiresCoverText: false,
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: { coverText?: string | null; rng?: FillerRng },
  ): string {
    const rng = options?.rng ?? defaultCsprngRng;
    const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
    const body = formatProseParagraphs(words, { rng });
    const cardRef = `CARD NO.: P-${rng.randint(10, 99)}/${rng.randint(100, 999)}`;
    const header = [
      _HEADER_LINES[0]!,
      cardRef,
      _HEADER_LINES[1]!,
      _HEADER_LINES[2]!,
    ];
    return frameDocument(header, body, _FOOTER_LINES);
  }
}

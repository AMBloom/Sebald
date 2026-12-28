/** Carrier 0x04 — Culinary Notice / Recipe Card (formal household instruction sheet). */

import {
  CARRIER_CULINARY,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
} from "../core/crypto";
import { ConfigError } from "../core/errors";
import { type FillerRng, defaultCsprngRng } from "../core/filler";
import {
  type CarrierGrammarSpec,
  DECOY_SLOT,
  bt,
  ct,
  renderGrammaticalProse,
  validateGrammarSpec,
} from "../core/grammar";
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
    protocolVersion: PROTOCOL_VERSION_V2,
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
    const rng = options?.rng ?? defaultCsprngRng;
    const version = options?.version ?? PROTOCOL_VERSION_V2;
    let body: string;
    if (version === PROTOCOL_VERSION_V1) {
      const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
      body = formatProseParagraphs(words, { rng });
    } else {
      if (options?.decoyNouns === undefined) {
        throw new ConfigError(
          "Grammar v2 rendering requires preloaded decoyNouns from lexicon_v2_nouns.",
        );
      }
      body = renderGrammaticalProse(
        slotMap,
        CULINARY_GRAMMAR_V2,
        options.decoyNouns,
        rng,
      );
    }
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

const D = DECOY_SLOT;

export const CULINARY_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x04,
  slug: "culinary",
  openings: Object.freeze([
    bt(["beside", "the", D, "waited", "this"]),
    bt(["beneath", "our", D, "rested", "that"]),
    bt(["inside", "each", D, "rested", "the"]),
    bt(["near", "their", D, "stood", "one"]),
    bt(["behind", "that", D, "sat", "our"]),
    bt(["above", "this", D, "hung", "every"]),
    bt(["around", "one", D, "settled", "their"]),
    bt(["within", "every", D, "remained", "the"]),
    bt(["against", "the", D, "leaned", "this"]),
    bt(["below", "our", D, "lay", "each"]),
    bt(["along", "their", D, "waited", "that"]),
    bt(["beyond", "the", D, "rested", "one"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["beside", "the"]),
      bt(["inside", "this"]),
      bt(["beneath", "that"]),
      bt(["within", "each"]),
      bt(["near", "our"]),
      bt(["above", "their"]),
      bt(["behind", "one"]),
      bt(["holding", "every"]),
      bt(["warming", "the"]),
      bt(["cooling", "this"]),
      bt(["covering", "that"]),
      bt(["lining", "each"]),
      bt(["around", "our"]),
      bt(["below", "their"]),
    ]),
    3: Object.freeze([
      bt(["gently", "beside", "the"]),
      bt(["slowly", "inside", "this"]),
      bt(["cooled", "beneath", "that"]),
      bt(["stored", "within", "each"]),
      bt(["placed", "near", "our"]),
      bt(["warmed", "above", "their"]),
      bt(["tucked", "behind", "one"]),
      bt(["resting", "below", "every"]),
      bt(["neatly", "covering", "the"]),
      bt(["lightly", "lining", "this"]),
      bt(["stewards", "washed", "the"], { startsSentence: true }),
      bt(["cooks", "prepared", "this"], { startsSentence: true }),
      bt(["helpers", "rinsed", "each"], { startsSentence: true }),
      bt(["keepers", "stored", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "warmed", "this"], { startsSentence: true }),
      bt(["this", D, "cooled", "our"], { startsSentence: true }),
      bt(["that", D, "covered", "each"], { startsSentence: true }),
      bt(["each", D, "lined", "the"], { startsSentence: true }),
      bt(["our", D, "held", "their"], { startsSentence: true }),
      bt(["their", D, "matched", "every"], { startsSentence: true }),
      bt(["one", D, "sheltered", "that"], { startsSentence: true }),
      bt(["no", D, "spoiled", "one"], { startsSentence: true }),
      bt(["and", "stewards", "checked", "the"], { commaAfterPrev: true }),
      bt(["while", "cooks", "warmed", "this"], { commaAfterPrev: true }),
      bt(["yet", "helpers", "wiped", "each"], { commaAfterPrev: true }),
      bt(["though", "keepers", "kept", "our"], { commaAfterPrev: true }),
      bt(["neatly", "rinsed", "beside", "that"]),
      bt(["carefully", "stored", "inside", "every"]),
      bt(["dryly", "wrapped", "beneath", "one"]),
      bt(["lightly", "dusted", "near", "their"]),
    ]),
    5: Object.freeze([
      bt(["while", "the", D, "warmed", "this"], { commaAfterPrev: true }),
      bt(["and", "that", D, "covered", "each"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "cooled", "the"], { commaAfterPrev: true }),
      bt(["though", "each", D, "lined", "one"], { commaAfterPrev: true }),
      bt(["before", "their", D, "held", "that"], { commaAfterPrev: true }),
      bt(["once", "this", D, "dried", "our"], { commaAfterPrev: true }),
      bt(["where", "one", D, "steeped", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "chilled", "the"], { commaAfterPrev: true }),
      bt(["as", "the", D, "simmered", "their"], { commaAfterPrev: true }),
      bt(["since", "no", D, "crowded", "this"], { commaAfterPrev: true }),
      bt(["when", "our", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "tainted", "one"], { commaAfterPrev: true }),
      bt(["beside", "the", D, "stood", "our"], { startsSentence: true }),
      bt(["inside", "this", D, "rested", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "rested", "each"], { startsSentence: true }),
      bt(["within", "each", D, "waited", "one"], { startsSentence: true }),
      bt(["near", "our", D, "sat", "their"], { startsSentence: true }),
      bt(["above", "their", D, "hung", "every"], { startsSentence: true }),
      bt(["behind", "one", D, "lay", "that"], { startsSentence: true }),
      bt(["below", "every", D, "settled", "this"], { startsSentence: true }),
      bt(["the", D, "gently", "warmed", "the"], { startsSentence: true }),
      bt(["that", D, "slowly", "cooled", "our"], { startsSentence: true }),
      bt(["this", D, "cleanly", "lined", "each"], { startsSentence: true }),
      bt(["each", D, "neatly", "matched", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "cooled", "beside", "this"], { commaAfterPrev: true }),
      bt(["while", "each", D, "waited", "inside", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "rested", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "stayed", "within", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "sat", "near", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "hung", "above", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "lay", "behind", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "settled", "below", "each"], { commaAfterPrev: true }),
      bt(["each", D, "awaited", "rinsing", "beside", "the"], { startsSentence: true }),
      bt(["our", D, "held", "parsley", "inside", "this"], { startsSentence: true }),
      bt(["that", D, "kept", "spices", "beneath", "that"], { startsSentence: true }),
      bt(["this", D, "needed", "drying", "near", "each"], { startsSentence: true }),
      bt(["inside", "that", D, "stewards", "stored", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "cooks", "placed", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "one", D, "helpers", "wiped", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "their", D, "keepers", "checked", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "notes", "listed", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "our", D, "labels", "marked", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "cooled", "slowly", "beside", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "rested", "dry", "inside", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "stayed", "covered", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "waited", "cleanly", "within", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "settled", "neatly", "near", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "hung", "upright", "above", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "lay", "flat", "behind", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "dried", "fully", "below", "each"], { commaAfterPrev: true }),
      bt(["inside", "our", D, "stewards", "neatly", "stored", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "cooks", "gently", "placed", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "that", D, "helpers", "safely", "kept", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "keepers", "dryly", "wrapped", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "their", D, "notes", "clearly", "marked", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "one", D, "labels", "plainly", "cited", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["below", "the", D, "boards", "quietly", "held", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "every", D, "racks", "calmly", "held", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "lined", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "covered", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "framed", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "warmed", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "cooled", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "shielded", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "inside", "one", D, "steeped", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "cooled", "our", D, "lined", "each"], { startsSentence: true }),
      bt(["beside", "this", D, "and", "our", D, "stood", "the"], { startsSentence: true }),
      bt(["inside", "that", D, "and", "each", D, "lay", "this"], { startsSentence: true }),
      bt(["beneath", "our", D, "near", "their", D, "rested", "that"], { startsSentence: true }),
      bt(["within", "one", D, "above", "every", D, "waited", "our"], { startsSentence: true }),
      bt(["behind", "their", D, "below", "this", D, "rested", "their"], { startsSentence: true }),
      bt(["near", "every", D, "and", "one", D, "sat", "one"], { startsSentence: true }),
      bt(["above", "the", D, "around", "that", D, "hung", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["inside", "the", "cool", "stone", "cellar"]),
    ct(["upon", "the", "upper", "wire", "rack"]),
    ct(["beside", "the", "warm", "iron", "range"]),
    ct(["away", "from", "direct", "window", "light"]),
    ct(["along", "the", "clean", "pantry", "shelf"]),
    ct(["until", "the", "next", "evening", "service"]),
    ct(["stewards", "wiped", "every", "pantry", "container"], { startsSentence: true }),
    ct(["our", D, "cooled", "slowly", "overnight"], { startsSentence: true }),
    ct(["that", D, "awaited", "morning", "service"], { startsSentence: true }),
    ct(["no", D, "required", "extra", "seasoning"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(CULINARY_GRAMMAR_V2);

/** Carrier 0x02 — Naturalist Field Log (observatory & expedition notebook). */

import {
  CARRIER_FIELD_LOG,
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
  ["at", "first", "light", "above", "the"],
  ["along", "the", "damp", "tidal", "shelf"],
  ["during", "the", "steady", "morning", "squall"],
  ["beneath", "low", "slate", "cloud", "cover"],
  ["near", "the", "northern", "stone", "marker"],
];

const _CLAUSES: readonly (readonly string[])[] = [
  ["the", "brass", "barometer", "registered", "a", "gradual", "decline", "while", "salt", "mist", "crossed", "the", "outer", "breakwater"],
  ["two", "gray", "herons", "held", "their", "stance", "among", "the", "reeds", "until", "the", "harbor", "ferry", "passed"],
  ["lichen", "colonies", "along", "the", "basalt", "wall", "remained", "damp", "and", "unusually", "pale", "after", "midnight", "rain"],
  ["wind", "shifted", "quietly", "toward", "the", "northwest", "carrying", "pine", "resin", "from", "the", "upper", "ridge"],
  ["fresh", "soil", "samples", "were", "sealed", "inside", "numbered", "glass", "jars", "and", "labeled", "in", "waterproof", "ink"],
  ["tide", "pools", "near", "the", "granite", "jetty", "contained", "small", "amber", "kelp", "fronds", "and", "smooth", "pebbles"],
  ["visibility", "across", "the", "estuary", "improved", "briefly", "before", "evening", "fog", "reclaimed", "the", "lighthouse", "point"],
  ["observers", "sketched", "fern", "venation", "using", "dry", "graphite", "to", "avoid", "smearing", "the", "linen", "pages"],
  ["a", "solitary", "curlew", "called", "twice", "from", "the", "mudflats", "then", "disappeared", "beyond", "the", "timber", "pilings"],
  ["frost", "gathered", "thinly", "upon", "the", "brass", "rain", "gauge", "well", "before", "dawn", "broke", "over", "the", "bay"],
  ["dried", "seed", "pods", "were", "pressed", "between", "sheets", "of", "unbleached", "blotting", "paper", "inside", "cedar", "boards"],
  ["the", "compass", "needle", "settled", "cleanly", "once", "moved", "away", "from", "the", "iron", "lantern", "frame"],
  ["surface", "water", "felt", "noticeably", "colder", "beside", "the", "shaded", "culvert", "than", "near", "the", "open", "channel"],
  ["field", "sketches", "and", "bearing", "tables", "were", "transcribed", "into", "the", "permanent", "observatory", "journal", "at", "dusk"],
];

validateWordPool(_OPENING_SEEDS, _CLAUSES);

const _HEADER_LINES: readonly string[] = [
  "V.F.D. // NATURALIST FIELD LOG",
  "STATION: North Ridge Observatory",
  "CONDITIONS: Barometer steady, low coastal cloud",
];

const _FOOTER_LINES: readonly string[] = [
  "Recorded in duplicate; brass hygrometer recalibrated before dusk.",
];

export class FieldLogCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_FIELD_LOG,
    slug: "field-log",
    name: "Naturalist Field Log",
    description:
      "Dated observatory and expedition notebook with weather and botanical notes.",
    aestheticTags: Object.freeze(["observatory", "naturalist", "field-notes"]),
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
        FIELD_LOG_GRAMMAR_V2,
        options.decoyNouns,
        rng,
      );
    }
    const entryNum = `ENTRY ${rng.randint(100, 999)}.${rng.randint(1, 9)}`;
    const header = [
      _HEADER_LINES[0]!,
      entryNum,
      _HEADER_LINES[1]!,
      _HEADER_LINES[2]!,
    ];
    return frameDocument(header, body, _FOOTER_LINES);
  }
}

const D = DECOY_SLOT;

export const FIELD_LOG_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x02,
  slug: "field-log",
  openings: Object.freeze([
    bt(["along", "the", D, "lay", "this"]),
    bt(["beneath", "our", D, "rested", "that"]),
    bt(["near", "each", D, "stood", "the"]),
    bt(["across", "their", D, "settled", "one"]),
    bt(["above", "that", D, "hung", "our"]),
    bt(["beside", "this", D, "waited", "every"]),
    bt(["below", "one", D, "settled", "their"]),
    bt(["behind", "every", D, "rested", "the"]),
    bt(["within", "the", D, "gleamed", "this"]),
    bt(["around", "our", D, "lingered", "each"]),
    bt(["toward", "their", D, "appeared", "that"]),
    bt(["beyond", "the", D, "stood", "one"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["along", "the"]),
      bt(["beneath", "this"]),
      bt(["across", "that"]),
      bt(["beside", "each"]),
      bt(["near", "our"]),
      bt(["above", "their"]),
      bt(["below", "one"]),
      bt(["behind", "every"]),
      bt(["facing", "the"]),
      bt(["overlooking", "this"]),
      bt(["bordering", "that"]),
      bt(["sheltering", "each"]),
      bt(["shading", "our"]),
      bt(["around", "their"]),
    ]),
    3: Object.freeze([
      bt(["damply", "beside", "the"]),
      bt(["quietly", "along", "this"]),
      bt(["resting", "beneath", "that"]),
      bt(["sheltered", "below", "each"]),
      bt(["perched", "above", "our"]),
      bt(["anchored", "near", "their"]),
      bt(["drifting", "across", "one"]),
      bt(["gathered", "behind", "every"]),
      bt(["lowly", "facing", "the"]),
      bt(["clearly", "bordering", "this"]),
      bt(["observers", "sketched", "the"], { startsSentence: true }),
      bt(["watchers", "sighted", "this"], { startsSentence: true }),
      bt(["keepers", "measured", "each"], { startsSentence: true }),
      bt(["surveys", "recorded", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "sheltered", "this"], { startsSentence: true }),
      bt(["this", D, "bordered", "our"], { startsSentence: true }),
      bt(["that", D, "shaded", "each"], { startsSentence: true }),
      bt(["each", D, "faced", "the"], { startsSentence: true }),
      bt(["our", D, "flanked", "their"], { startsSentence: true }),
      bt(["their", D, "marked", "every"], { startsSentence: true }),
      bt(["one", D, "crossed", "that"], { startsSentence: true }),
      bt(["no", D, "hid", "one"], { startsSentence: true }),
      bt(["and", "observers", "noted", "the"], { commaAfterPrev: true }),
      bt(["while", "watchers", "tracked", "this"], { commaAfterPrev: true }),
      bt(["yet", "keepers", "logged", "each"], { commaAfterPrev: true }),
      bt(["though", "gusts", "brushed", "our"], { commaAfterPrev: true }),
      bt(["partially", "hidden", "beneath", "that"]),
      bt(["thinly", "frosted", "along", "every"]),
      bt(["quietly", "anchored", "near", "one"]),
      bt(["clearly", "visible", "across", "their"]),
    ]),
    5: Object.freeze([
      bt(["while", "the", D, "shaded", "this"], { commaAfterPrev: true }),
      bt(["and", "that", D, "bordered", "each"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "sheltered", "the"], { commaAfterPrev: true }),
      bt(["though", "each", D, "faced", "one"], { commaAfterPrev: true }),
      bt(["before", "their", D, "crossed", "that"], { commaAfterPrev: true }),
      bt(["once", "this", D, "cleared", "our"], { commaAfterPrev: true }),
      bt(["where", "one", D, "flanked", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "masked", "the"], { commaAfterPrev: true }),
      bt(["as", "the", D, "mirrored", "their"], { commaAfterPrev: true }),
      bt(["since", "no", D, "blocked", "this"], { commaAfterPrev: true }),
      bt(["when", "our", D, "revealed", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "obscured", "one"], { commaAfterPrev: true }),
      bt(["beneath", "the", D, "rested", "our"], { startsSentence: true }),
      bt(["along", "this", D, "lay", "the"], { startsSentence: true }),
      bt(["near", "that", D, "stood", "each"], { startsSentence: true }),
      bt(["above", "each", D, "hung", "one"], { startsSentence: true }),
      bt(["beside", "our", D, "waited", "their"], { startsSentence: true }),
      bt(["behind", "their", D, "rested", "every"], { startsSentence: true }),
      bt(["across", "one", D, "gleamed", "that"], { startsSentence: true }),
      bt(["around", "every", D, "lingered", "this"], { startsSentence: true }),
      bt(["the", D, "faintly", "marked", "the"], { startsSentence: true }),
      bt(["that", D, "quietly", "shaded", "our"], { startsSentence: true }),
      bt(["this", D, "briefly", "framed", "each"], { startsSentence: true }),
      bt(["each", D, "clearly", "cleared", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "lingered", "along", "this"], { commaAfterPrev: true }),
      bt(["while", "each", D, "waited", "near", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "rested", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "hovered", "above", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "settled", "below", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "stood", "beside", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "drifted", "across", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "gathered", "behind", "each"], { commaAfterPrev: true }),
      bt(["each", D, "showed", "moisture", "near", "the"], { startsSentence: true }),
      bt(["our", D, "caught", "drizzle", "along", "this"], { startsSentence: true }),
      bt(["that", D, "held", "pebbles", "beneath", "that"], { startsSentence: true }),
      bt(["this", D, "trapped", "frost", "above", "each"], { startsSentence: true }),
      bt(["along", "that", D, "observers", "found", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "this", D, "watchers", "logged", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "one", D, "keepers", "sighted", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "their", D, "sketches", "noted", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "each", D, "readings", "placed", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["across", "our", D, "entries", "tracked", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "drifted", "slowly", "along", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "rested", "quietly", "beneath", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "waited", "motionless", "near", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "hovered", "briefly", "above", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "settled", "softly", "below", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "stood", "damp", "beside", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "shone", "pale", "across", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "cooled", "thinly", "behind", "each"], { commaAfterPrev: true }),
      bt(["along", "our", D, "observers", "quietly", "noted", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "this", D, "watchers", "briefly", "logged", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "that", D, "keepers", "safely", "mapped", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "each", D, "surveys", "clearly", "marked", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "their", D, "entries", "calmly", "cited", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "one", D, "sketches", "neatly", "placed", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["across", "the", D, "readers", "slowly", "tracked", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["around", "every", D, "records", "plainly", "listed", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "bordered", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "flanked", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "shaded", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "sheltered", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "marked", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "shielded", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "along", "one", D, "framed", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "cleared", "our", D, "bordered", "each"], { startsSentence: true }),
      bt(["along", "this", D, "and", "our", D, "lay", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "and", "each", D, "rested", "this"], { startsSentence: true }),
      bt(["near", "our", D, "beside", "their", D, "stood", "that"], { startsSentence: true }),
      bt(["above", "one", D, "beyond", "every", D, "hung", "our"], { startsSentence: true }),
      bt(["behind", "their", D, "below", "this", D, "rested", "their"], { startsSentence: true }),
      bt(["across", "every", D, "and", "one", D, "gleamed", "one"], { startsSentence: true }),
      bt(["around", "the", D, "near", "that", D, "lingered", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["before", "evening", "coastal", "fog", "returned"]),
    ct(["above", "the", "outer", "granite", "breakwater"]),
    ct(["across", "the", "estuary", "before", "dawn"]),
    ct(["beneath", "low", "slate", "cloud", "cover"]),
    ct(["during", "the", "quiet", "midnight", "squall"]),
    ct(["beyond", "the", "northern", "jetty", "marker"]),
    ct(["observers", "closed", "the", "observatory", "journal"], { startsSentence: true }),
    ct(["our", D, "remained", "cold", "until", "dusk"], { startsSentence: true }),
    ct(["that", D, "awaited", "dry", "sunlight"], { startsSentence: true }),
    ct(["no", D, "showed", "further", "drift"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(FIELD_LOG_GRAMMAR_V2);

/** Carrier 0x05 — Inventory Manifest / Errata Slip (warehouse audit addendum). */

import {
  CARRIER_MANIFEST,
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
  ["upon", "opening", "the", "north", "warehouse"],
  ["dock", "clerks", "inspected", "every", "crate"],
  ["reconciliation", "of", "the", "autumn", "ledger"],
  ["pending", "formal", "audit", "by", "clerks"],
  ["following", "receipt", "of", "barge", "four"],
];

const _CLAUSES: readonly (readonly string[])[] = [
  ["three", "pine", "crates", "containing", "brass", "hinges", "arrived", "intact", "beneath", "tarred", "canvas", "covers", "at", "pier", "two"],
  ["an", "errata", "slip", "amended", "the", "prior", "weight", "entry", "for", "coiled", "hemp", "rope", "and", "iron", "anchors"],
  ["numbered", "stencil", "tags", "matched", "the", "carbon", "manifest", "except", "where", "salt", "spray", "blurred", "the", "lower", "ink"],
  ["spare", "lantern", "chimneys", "were", "packed", "in", "wood", "shavings", "and", "moved", "to", "the", "dry", "mezzanine"],
  ["the", "tally", "sheet", "recorded", "twelve", "bundles", "of", "waxed", "twine", "awaiting", "transfer", "to", "building", "west"],
  ["damaged", "cedar", "slats", "on", "pallet", "nine", "were", "photographed", "and", "repaired", "before", "noon", "inspection"],
  ["warehouse", "staff", "logged", "zero", "breakage", "among", "the", "glass", "carboys", "stored", "along", "the", "concrete", "aisle"],
  ["one", "unmarked", "tin", "trunk", "was", "placed", "under", "temporary", "custody", "pending", "verification", "of", "its", "bill"],
  ["customs", "clerks", "stamped", "the", "outer", "folio", "after", "checking", "the", "copper", "seals", "against", "our", "register"],
  ["chalk", "tallies", "along", "the", "sliding", "timber", "door", "were", "copied", "into", "permanent", "ink", "at", "closing"],
  ["surplus", "canvas", "sacks", "and", "folded", "tarpaulins", "now", "occupy", "bay", "four", "beside", "the", "freight", "scale"],
  ["all", "corrected", "figures", "must", "bear", "both", "clerk", "initials", "and", "the", "date", "of", "dock", "delivery"],
  ["crates", "bound", "for", "the", "inland", "depot", "were", "weighed", "twice", "to", "confirm", "proper", "carriage", "balance"],
  ["the", "final", "reconciliation", "sheet", "awaits", "countersignature", "from", "the", "senior", "auditor", "before", "archival", "binding"],
];

validateWordPool(_OPENING_SEEDS, _CLAUSES);

const _HEADER_LINES: readonly string[] = [
  "V.F.D. // INVENTORY MANIFEST",
  "LEDGER: Wharf & Warehouse Audit",
  "STATUS: Pending final reconciliation",
];

const _FOOTER_LINES: readonly string[] = [
  "Any discrepancy requires written errata initialed by the warehouse clerk.",
];

export class ManifestCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_MANIFEST,
    slug: "manifest",
    name: "Inventory Manifest / Errata Slip",
    description:
      "Warehouse audit catalog addendum with crate notes and errata framing.",
    aestheticTags: Object.freeze(["manifest", "inventory", "errata"]),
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
        MANIFEST_GRAMMAR_V2,
        options.decoyNouns,
        rng,
      );
    }
    const lotCode = `DOCKET: W-${rng.randint(1000, 9999)}`;
    const header = [
      _HEADER_LINES[0]!,
      lotCode,
      _HEADER_LINES[1]!,
      _HEADER_LINES[2]!,
    ];
    return frameDocument(header, body, _FOOTER_LINES);
  }
}

const D = DECOY_SLOT;

export const MANIFEST_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x05,
  slug: "manifest",
  openings: Object.freeze([
    bt(["inside", "the", D, "rested", "this"]),
    bt(["beneath", "our", D, "waited", "that"]),
    bt(["beside", "each", D, "stood", "the"]),
    bt(["along", "their", D, "rested", "one"]),
    bt(["within", "that", D, "lay", "our"]),
    bt(["behind", "this", D, "sat", "every"]),
    bt(["near", "one", D, "leaned", "their"]),
    bt(["above", "every", D, "hung", "the"]),
    bt(["against", "the", D, "leaned", "this"]),
    bt(["below", "our", D, "settled", "each"]),
    bt(["across", "their", D, "waited", "that"]),
    bt(["around", "the", D, "stood", "one"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["inside", "the"]),
      bt(["beneath", "this"]),
      bt(["beside", "that"]),
      bt(["within", "each"]),
      bt(["along", "our"]),
      bt(["behind", "their"]),
      bt(["near", "one"]),
      bt(["bearing", "every"]),
      bt(["containing", "the"]),
      bt(["matching", "this"]),
      bt(["tagging", "that"]),
      bt(["marking", "each"]),
      bt(["above", "our"]),
      bt(["against", "their"]),
    ]),
    3: Object.freeze([
      bt(["stacked", "inside", "the"]),
      bt(["packed", "beneath", "this"]),
      bt(["logged", "beside", "that"]),
      bt(["stored", "within", "each"]),
      bt(["placed", "along", "our"]),
      bt(["held", "behind", "their"]),
      bt(["weighed", "near", "one"]),
      bt(["strapped", "above", "every"]),
      bt(["clearly", "matching", "the"]),
      bt(["neatly", "bearing", "this"]),
      bt(["clerks", "tallied", "the"], { startsSentence: true }),
      bt(["loaders", "inspected", "this"], { startsSentence: true }),
      bt(["auditors", "weighed", "each"], { startsSentence: true }),
      bt(["stewards", "logged", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "matched", "this"], { startsSentence: true }),
      bt(["this", D, "contained", "our"], { startsSentence: true }),
      bt(["that", D, "tallied", "each"], { startsSentence: true }),
      bt(["each", D, "marked", "the"], { startsSentence: true }),
      bt(["our", D, "bordered", "their"], { startsSentence: true }),
      bt(["their", D, "flanked", "every"], { startsSentence: true }),
      bt(["one", D, "balanced", "that"], { startsSentence: true }),
      bt(["no", D, "damaged", "one"], { startsSentence: true }),
      bt(["and", "clerks", "tagged", "the"], { commaAfterPrev: true }),
      bt(["while", "loaders", "checked", "this"], { commaAfterPrev: true }),
      bt(["yet", "auditors", "logged", "each"], { commaAfterPrev: true }),
      bt(["though", "stewards", "weighed", "our"], { commaAfterPrev: true }),
      bt(["safely", "stacked", "inside", "that"]),
      bt(["tightly", "strapped", "beneath", "every"]),
      bt(["clearly", "stenciled", "beside", "one"]),
      bt(["plainly", "listed", "within", "their"]),
    ]),
    5: Object.freeze([
      bt(["while", "the", D, "matched", "this"], { commaAfterPrev: true }),
      bt(["and", "that", D, "tallied", "each"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "cleared", "the"], { commaAfterPrev: true }),
      bt(["though", "each", D, "marked", "one"], { commaAfterPrev: true }),
      bt(["before", "their", D, "moved", "that"], { commaAfterPrev: true }),
      bt(["once", "this", D, "passed", "our"], { commaAfterPrev: true }),
      bt(["where", "one", D, "bounded", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "reached", "the"], { commaAfterPrev: true }),
      bt(["as", "the", D, "balanced", "their"], { commaAfterPrev: true }),
      bt(["since", "no", D, "delayed", "this"], { commaAfterPrev: true }),
      bt(["when", "our", D, "covered", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "shifted", "one"], { commaAfterPrev: true }),
      bt(["inside", "the", D, "waited", "our"], { startsSentence: true }),
      bt(["beneath", "this", D, "rested", "the"], { startsSentence: true }),
      bt(["beside", "that", D, "stood", "each"], { startsSentence: true }),
      bt(["within", "each", D, "lay", "one"], { startsSentence: true }),
      bt(["along", "our", D, "sat", "their"], { startsSentence: true }),
      bt(["behind", "their", D, "leaned", "every"], { startsSentence: true }),
      bt(["near", "one", D, "settled", "that"], { startsSentence: true }),
      bt(["above", "every", D, "hung", "this"], { startsSentence: true }),
      bt(["the", D, "clearly", "matched", "the"], { startsSentence: true }),
      bt(["that", D, "plainly", "listed", "our"], { startsSentence: true }),
      bt(["this", D, "briefly", "held", "each"], { startsSentence: true }),
      bt(["each", D, "neatly", "tracked", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "waited", "inside", "this"], { commaAfterPrev: true }),
      bt(["while", "each", D, "rested", "beneath", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "stood", "beside", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "stayed", "within", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "sat", "along", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "leaned", "behind", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "settled", "near", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "hung", "above", "each"], { commaAfterPrev: true }),
      bt(["each", D, "awaited", "tallying", "inside", "the"], { startsSentence: true }),
      bt(["our", D, "bore", "weights", "beneath", "this"], { startsSentence: true }),
      bt(["that", D, "held", "parcels", "beside", "that"], { startsSentence: true }),
      bt(["this", D, "needed", "tags", "within", "each"], { startsSentence: true }),
      bt(["inside", "that", D, "clerks", "logged", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "this", D, "loaders", "stacked", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "one", D, "auditors", "checked", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["along", "their", D, "stewards", "counted", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "sheets", "listed", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "our", D, "chalk", "cited", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "waited", "safely", "inside", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "rested", "intact", "beneath", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "stood", "upright", "beside", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "stayed", "dry", "within", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "moved", "cleanly", "along", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "leaned", "firmly", "behind", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "settled", "flat", "near", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "hung", "tightly", "above", "each"], { commaAfterPrev: true }),
      bt(["inside", "our", D, "clerks", "firmly", "lashed", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "this", D, "loaders", "neatly", "stacked", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "that", D, "auditors", "safely", "logged", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "stewards", "briefly", "tagged", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["along", "their", D, "sheets", "clearly", "listed", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "one", D, "keepers", "calmly", "held", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "the", D, "crews", "quietly", "weighed", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "every", D, "marks", "plainly", "noted", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "matched", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "flanked", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "balanced", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "marked", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "bounded", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "covered", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "shielded", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "inside", "one", D, "tagged", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "cleared", "our", D, "matched", "each"], { startsSentence: true }),
      bt(["inside", "this", D, "and", "our", D, "waited", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "and", "each", D, "rested", "this"], { startsSentence: true }),
      bt(["beside", "our", D, "near", "their", D, "stood", "that"], { startsSentence: true }),
      bt(["within", "one", D, "above", "every", D, "lay", "our"], { startsSentence: true }),
      bt(["behind", "their", D, "below", "this", D, "sat", "their"], { startsSentence: true }),
      bt(["along", "every", D, "and", "one", D, "leaned", "one"], { startsSentence: true }),
      bt(["above", "the", D, "against", "that", D, "hung", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["along", "the", "dry", "concrete", "aisle"]),
    ct(["upon", "the", "locked", "warehouse", "mezzanine"]),
    ct(["before", "the", "closing", "hour", "bell"]),
    ct(["beneath", "tarred", "canvas", "near", "dock"]),
    ct(["during", "the", "routine", "morning", "audit"]),
    ct(["prior", "to", "inland", "rail", "transfer"]),
    ct(["clerks", "filed", "the", "written", "errata"], { startsSentence: true }),
    ct(["our", D, "passed", "final", "reconciliation"], { startsSentence: true }),
    ct(["that", D, "awaited", "dock", "clearance"], { startsSentence: true }),
    ct(["no", D, "showed", "any", "discrepancy"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(MANIFEST_GRAMMAR_V2);

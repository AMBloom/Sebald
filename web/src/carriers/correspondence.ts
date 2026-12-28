/** Carrier 0x01 — Archival Correspondence (typed mid-century memorandum). */

import {
  CARRIER_CORRESPONDENCE,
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
  ["further", "to", "our", "earlier", "memorandum"],
  ["pursuant", "to", "the", "standing", "directive"],
  ["please", "accept", "this", "brief", "dispatch"],
  ["with", "reference", "to", "docket", "seven"],
  ["in", "reply", "to", "your", "inquiry"],
];

const _CLAUSES: readonly (readonly string[])[] = [
  ["the", "clerical", "desk", "has", "indexed", "the", "carbon", "copies", "and", "placed", "them", "inside", "the", "chronological", "binder"],
  ["kindly", "forward", "any", "signed", "amendments", "by", "ordinary", "courier", "before", "the", "friday", "bell"],
  ["we", "regret", "to", "confirm", "that", "two", "routing", "slips", "remained", "uninitialed", "during", "the", "morning", "audit"],
  ["all", "blue", "ledger", "sheets", "were", "blotted", "dry", "and", "secured", "within", "the", "oak", "filing", "cabinet"],
  ["the", "acting", "registrar", "noted", "your", "objection", "regarding", "postage", "stamps", "on", "outgoing", "envelopes"],
  ["correspondence", "marked", "routine", "will", "wait", "upon", "the", "west", "annex", "table", "until", "monday", "noon"],
  ["no", "additional", "stationery", "is", "required", "provided", "the", "typewriter", "ribbon", "lasts", "through", "november"],
  ["duplicate", "receipts", "for", "lamp", "oil", "and", "twine", "have", "been", "verified", "against", "the", "petty", "cash", "book"],
  ["should", "further", "clarification", "prove", "necessary", "please", "annotate", "the", "margin", "in", "slate", "pencil"],
  ["the", "evening", "messenger", "departed", "promptly", "after", "the", "transom", "was", "latched", "against", "the", "harbor", "draft"],
  ["our", "office", "maintains", "strict", "silence", "concerning", "matters", "awaiting", "formal", "committee", "endorsement"],
  ["wax", "seals", "and", "brass", "weights", "were", "returned", "to", "the", "locked", "cupboard", "without", "incident"],
  ["kindly", "acknowledge", "receipt", "by", "returning", "the", "lower", "stub", "under", "plain", "linen", "cover"],
  ["the", "assistant", "stenographer", "corrected", "three", "minor", "typographical", "errors", "found", "in", "the", "prior", "folio"],
];

validateWordPool(_OPENING_SEEDS, _CLAUSES);

const _HEADER_LINES: readonly string[] = [
  "V.F.D. // ARCHIVAL CORRESPONDENCE",
  "OFFICE: West Annex, Desk IV",
  "ROUTING: Internal Courier — Retain Duplicate",
];

const _FOOTER_LINES: readonly string[] = [
  "Signed, Acting Registrar — Copy retained in chronological binder.",
];

export class CorrespondenceCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_CORRESPONDENCE,
    slug: "correspondence",
    name: "Archival Correspondence",
    description:
      "Typed mid-century office memorandum with formal salutation and sign-off.",
    aestheticTags: Object.freeze(["memorandum", "bureaucratic", "formal"]),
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
        CORRESPONDENCE_GRAMMAR_V2,
        options.decoyNouns,
        rng,
      );
    }
    const fileCode = `REF-W${rng.randint(100, 999)}-${rng.randint(10, 99)}`;
    const header = [
      _HEADER_LINES[0]!,
      `FILE REF: ${fileCode}`,
      _HEADER_LINES[1]!,
      _HEADER_LINES[2]!,
    ];
    return frameDocument(header, body, _FOOTER_LINES);
  }
}

const D = DECOY_SLOT;

export const CORRESPONDENCE_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x01,
  slug: "correspondence",
  openings: Object.freeze([
    bt(["beside", "our", D, "waited", "this"]),
    bt(["regarding", "the", D, "stood", "each"]),
    bt(["within", "their", D, "remained", "that"]),
    bt(["following", "that", D, "rested", "our"]),
    bt(["against", "this", D, "stood", "every"]),
    bt(["beneath", "one", D, "waited", "the"]),
    bt(["beside", "each", D, "sat", "their"]),
    bt(["concerning", "our", D, "appeared", "one"]),
    bt(["behind", "every", D, "lay", "this"]),
    bt(["inside", "the", D, "leaned", "that"]),
    bt(["beyond", "their", D, "settled", "no"]),
    bt(["near", "that", D, "waited", "our"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["regarding", "the"]),
      bt(["concerning", "this"]),
      bt(["beside", "that"]),
      bt(["within", "each"]),
      bt(["inside", "our"]),
      bt(["beneath", "their"]),
      bt(["behind", "one"]),
      bt(["bearing", "every"]),
      bt(["noting", "the"]),
      bt(["referencing", "this"]),
      bt(["citing", "that"]),
      bt(["forwarding", "each"]),
      bt(["enclosing", "our"]),
      bt(["reviewing", "their"]),
    ]),
    3: Object.freeze([
      bt(["filed", "inside", "the"]),
      bt(["retained", "within", "this"]),
      bt(["listed", "beneath", "that"]),
      bt(["routed", "beside", "each"]),
      bt(["copied", "behind", "our"]),
      bt(["noted", "near", "their"]),
      bt(["cited", "under", "one"]),
      bt(["held", "above", "every"]),
      bt(["politely", "forwarding", "the"]),
      bt(["formally", "referencing", "this"]),
      bt(["clerks", "acknowledged", "the"], { startsSentence: true }),
      bt(["staff", "initialed", "this"], { startsSentence: true }),
      bt(["officers", "retained", "each"], { startsSentence: true }),
      bt(["couriers", "delivered", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "prompted", "this"], { startsSentence: true }),
      bt(["our", D, "enclosed", "that"], { startsSentence: true }),
      bt(["that", D, "endorsed", "each"], { startsSentence: true }),
      bt(["this", D, "amended", "the"], { startsSentence: true }),
      bt(["each", D, "preceded", "their"], { startsSentence: true }),
      bt(["their", D, "confirmed", "our"], { startsSentence: true }),
      bt(["one", D, "accompanied", "every"], { startsSentence: true }),
      bt(["no", D, "delayed", "one"], { startsSentence: true }),
      bt(["and", "clerks", "copied", "the"], { commaAfterPrev: true }),
      bt(["while", "staff", "routed", "this"], { commaAfterPrev: true }),
      bt(["yet", "officers", "cited", "each"], { commaAfterPrev: true }),
      bt(["though", "couriers", "held", "our"], { commaAfterPrev: true }),
      bt(["kindly", "retained", "inside", "that"]),
      bt(["duly", "attached", "beside", "every"]),
      bt(["formally", "recorded", "beneath", "one"]),
      bt(["quietly", "bound", "within", "their"]),
    ]),
    5: Object.freeze([
      bt(["and", "the", D, "endorsed", "this"], { commaAfterPrev: true }),
      bt(["while", "our", D, "retained", "that"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "omitted", "each"], { commaAfterPrev: true }),
      bt(["though", "each", D, "preceded", "the"], { commaAfterPrev: true }),
      bt(["before", "their", D, "enclosed", "one"], { commaAfterPrev: true }),
      bt(["once", "this", D, "confirmed", "our"], { commaAfterPrev: true }),
      bt(["since", "one", D, "amended", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "cited", "their"], { commaAfterPrev: true }),
      bt(["as", "the", D, "governed", "that"], { commaAfterPrev: true }),
      bt(["when", "no", D, "delayed", "this"], { commaAfterPrev: true }),
      bt(["where", "our", D, "listed", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "revoked", "one"], { commaAfterPrev: true }),
      bt(["within", "the", D, "sat", "our"], { startsSentence: true }),
      bt(["beside", "this", D, "waited", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "rested", "each"], { startsSentence: true }),
      bt(["inside", "each", D, "remained", "one"], { startsSentence: true }),
      bt(["behind", "our", D, "stood", "their"], { startsSentence: true }),
      bt(["near", "their", D, "appeared", "every"], { startsSentence: true }),
      bt(["above", "one", D, "waited", "that"], { startsSentence: true }),
      bt(["against", "every", D, "leaned", "this"], { startsSentence: true }),
      bt(["our", D, "duly", "confirmed", "the"], { startsSentence: true }),
      bt(["that", D, "formally", "noted", "our"], { startsSentence: true }),
      bt(["this", D, "briefly", "cited", "each"], { startsSentence: true }),
      bt(["each", D, "promptly", "matched", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "waited", "inside", "this"], { commaAfterPrev: true }),
      bt(["while", "our", D, "remained", "beside", "that"], { commaAfterPrev: true }),
      bt(["yet", "each", D, "rested", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "lay", "near", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "stood", "behind", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "sat", "within", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "leaned", "against", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "appeared", "under", "each"], { commaAfterPrev: true }),
      bt(["each", D, "awaited", "signature", "beside", "the"], { startsSentence: true }),
      bt(["our", D, "held", "objections", "regarding", "this"], { startsSentence: true }),
      bt(["that", D, "bore", "initials", "inside", "that"], { startsSentence: true }),
      bt(["this", D, "needed", "postage", "beyond", "each"], { startsSentence: true }),
      bt(["within", "that", D, "clerks", "filed", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "staff", "bound", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["regarding", "one", D, "officers", "noted", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "their", D, "couriers", "kept", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["inside", "each", D, "secretaries", "copied", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "our", D, "auditors", "logged", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "waited", "quietly", "inside", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "remained", "sealed", "beside", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "rested", "neatly", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "stood", "ready", "near", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "arrived", "intact", "within", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "stayed", "locked", "behind", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "lay", "flat", "under", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "settled", "dry", "above", "each"], { commaAfterPrev: true }),
      bt(["within", "our", D, "clerks", "duly", "filed", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "staff", "neatly", "copied", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "that", D, "officers", "safely", "kept", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["inside", "each", D, "readers", "briefly", "cited", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["behind", "their", D, "couriers", "calmly", "held", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "one", D, "auditors", "quietly", "logged", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "the", D, "keepers", "clearly", "marked", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["under", "every", D, "secretaries", "plainly", "noted", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "preceded", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "endorsed", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "framed", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "amended", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "cited", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "covered", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "inside", "one", D, "backed", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "arrived", "our", D, "endorsed", "each"], { startsSentence: true }),
      bt(["beside", "this", D, "and", "our", D, "waited", "the"], { startsSentence: true }),
      bt(["within", "that", D, "and", "each", D, "lay", "this"], { startsSentence: true }),
      bt(["beneath", "our", D, "near", "their", D, "rested", "that"], { startsSentence: true }),
      bt(["inside", "one", D, "above", "every", D, "sat", "our"], { startsSentence: true }),
      bt(["behind", "their", D, "under", "this", D, "stood", "their"], { startsSentence: true }),
      bt(["near", "every", D, "and", "one", D, "remained", "one"], { startsSentence: true }),
      bt(["above", "the", D, "beyond", "that", D, "hung", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["inside", "the", "chronological", "annex", "binder"]),
    ct(["before", "friday", "noon", "courier", "dispatch"]),
    ct(["beneath", "dry", "blotting", "paper", "overnight"]),
    ct(["upon", "the", "west", "annex", "table"]),
    ct(["until", "the", "next", "morning", "audit"]),
    ct(["under", "plain", "unbleached", "linen", "cover"]),
    ct(["clerks", "retained", "one", "duplicate", "copy"], { startsSentence: true }),
    ct(["our", D, "required", "no", "further", "postage"], { startsSentence: true }),
    ct(["that", D, "awaited", "quiet", "endorsement"], { startsSentence: true }),
    ct(["no", D, "warranted", "immediate", "reply"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(CORRESPONDENCE_GRAMMAR_V2);

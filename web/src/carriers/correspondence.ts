/** Carrier 0x01 — Archival Correspondence (typed mid-century memorandum). */

import { CARRIER_CORRESPONDENCE } from "../core/crypto";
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
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: { coverText?: string | null; rng?: FillerRng },
  ): string {
    const rng = options?.rng ?? defaultCsprngRng;
    const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
    const body = formatProseParagraphs(words, { rng });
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

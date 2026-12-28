/** Carrier 0x03 — Theatrical Playbill / Critique (dry municipal arts column). */

import {
  CARRIER_PLAYBILL,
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
  ["although", "the", "printed", "programme", "promised"],
  ["curtain", "rose", "precisely", "six", "minutes"],
  ["from", "the", "rear", "balcony", "seating"],
  ["during", "the", "long", "second", "intermission"],
  ["municipal", "audiences", "assembled", "with", "quiet"],
];

const _CLAUSES: readonly (readonly string[])[] = [
  ["the", "stage", "manager", "adjusted", "the", "amber", "footlights", "while", "patrons", "folded", "their", "creased", "playbills"],
  ["acoustic", "damping", "along", "the", "velvet", "boxes", "softened", "every", "aside", "spoken", "near", "the", "proscenium", "arch"],
  ["a", "lone", "cellist", "maintained", "admirable", "restraint", "throughout", "an", "otherwise", "ambitious", "overture"],
  ["painted", "canvas", "backdrops", "depicted", "an", "autumn", "harbor", "with", "more", "thrift", "than", "persuasion"],
  ["the", "principal", "performer", "delivered", "each", "line", "with", "measured", "gravity", "and", "almost", "no", "visible", "hurry"],
  ["ushers", "reminded", "late", "arrivals", "to", "wait", "beside", "the", "marble", "lobby", "until", "the", "scene", "change"],
  ["wardrobe", "staff", "favored", "wool", "coats", "and", "muted", "charcoal", "hats", "suitable", "for", "an", "overcast", "matinee"],
  ["applause", "remained", "polite", "yet", "brief", "suggesting", "the", "evening", "review", "would", "adopt", "a", "measured", "tone"],
  ["brass", "chimes", "sounded", "thrice", "inside", "the", "foyer", "before", "the", "heavy", "crimson", "curtain", "parted", "again"],
  ["the", "lighting", "plot", "relied", "heavily", "upon", "cool", "slate", "lanterns", "suspended", "behind", "gauze", "scrims"],
  ["critics", "in", "row", "four", "compared", "penciled", "notes", "while", "stagehands", "rolled", "timber", "pillars", "offstage"],
  ["no", "encore", "was", "offered", "and", "the", "cloakroom", "queue", "dispersed", "into", "damp", "evening", "drizzle"],
  ["the", "printed", "errata", "insert", "corrected", "two", "misspelled", "surnames", "among", "the", "ensemble", "credits"],
  ["despite", "a", "minor", "prop", "delay", "during", "act", "three", "the", "company", "concluded", "with", "tidy", "precision"],
];

validateWordPool(_OPENING_SEEDS, _CLAUSES);

const _HEADER_LINES: readonly string[] = [
  "V.F.D. // OPENING NIGHT NOTICE",
  "HOUSE: Municipal Lyceum",
  "PROGRAMME: Matinee & Evening Performance",
];

const _FOOTER_LINES: readonly string[] = [
  "Intermission chimes sound thrice; late arrivals seated in the rear gallery.",
];

export class PlaybillCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_PLAYBILL,
    slug: "playbill",
    name: "Theatrical Playbill / Critique",
    description:
      "Opening-night programme notice and dry, unimpressed arts column.",
    aestheticTags: Object.freeze(["theatrical", "critique", "playbill"]),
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
        PLAYBILL_GRAMMAR_V2,
        options.decoyNouns,
        rng,
      );
    }
    const seatNote = `EDITION: Gallery Notice No. ${rng.randint(12, 98)}`;
    const header = [
      _HEADER_LINES[0]!,
      seatNote,
      _HEADER_LINES[1]!,
      _HEADER_LINES[2]!,
    ];
    return frameDocument(header, body, _FOOTER_LINES);
  }
}

const D = DECOY_SLOT;

export const PLAYBILL_GRAMMAR_V2: CarrierGrammarSpec = Object.freeze({
  carrierId: 0x03,
  slug: "playbill",
  openings: Object.freeze([
    bt(["behind", "the", D, "waited", "this"]),
    bt(["beside", "our", D, "stood", "that"]),
    bt(["beneath", "each", D, "rested", "the"]),
    bt(["above", "their", D, "hung", "one"]),
    bt(["near", "that", D, "appeared", "our"]),
    bt(["inside", "this", D, "gleamed", "every"]),
    bt(["beyond", "one", D, "waited", "their"]),
    bt(["along", "every", D, "leaned", "the"]),
    bt(["before", "the", D, "lay", "this"]),
    bt(["around", "our", D, "sat", "each"]),
    bt(["within", "their", D, "remained", "that"]),
    bt(["against", "the", D, "settled", "one"]),
  ]),
  bridges: Object.freeze({
    2: Object.freeze([
      bt(["beside", "the"]),
      bt(["behind", "this"]),
      bt(["beneath", "that"]),
      bt(["above", "each"]),
      bt(["within", "our"]),
      bt(["near", "their"]),
      bt(["beyond", "one"]),
      bt(["framing", "every"]),
      bt(["lighting", "the"]),
      bt(["echoing", "this"]),
      bt(["facing", "that"]),
      bt(["shading", "each"]),
      bt(["around", "our"]),
      bt(["before", "their"]),
    ]),
    3: Object.freeze([
      bt(["dimly", "beside", "the"]),
      bt(["quietly", "behind", "this"]),
      bt(["placed", "beneath", "that"]),
      bt(["hung", "above", "each"]),
      bt(["seated", "near", "our"]),
      bt(["framed", "within", "their"]),
      bt(["staged", "beyond", "one"]),
      bt(["rested", "before", "every"]),
      bt(["softly", "lighting", "the"]),
      bt(["neatly", "framing", "this"]),
      bt(["ushers", "pointed", "the"], { startsSentence: true }),
      bt(["patrons", "studied", "this"], { startsSentence: true }),
      bt(["critics", "noted", "each"], { startsSentence: true }),
      bt(["actors", "faced", "our"], { startsSentence: true }),
    ]),
    4: Object.freeze([
      bt(["the", D, "framed", "this"], { startsSentence: true }),
      bt(["this", D, "echoed", "our"], { startsSentence: true }),
      bt(["that", D, "steered", "each"], { startsSentence: true }),
      bt(["each", D, "matched", "the"], { startsSentence: true }),
      bt(["our", D, "shaded", "their"], { startsSentence: true }),
      bt(["their", D, "flanked", "every"], { startsSentence: true }),
      bt(["one", D, "marked", "that"], { startsSentence: true }),
      bt(["no", D, "spoiled", "one"], { startsSentence: true }),
      bt(["and", "patrons", "viewed", "the"], { commaAfterPrev: true }),
      bt(["while", "critics", "noted", "this"], { commaAfterPrev: true }),
      bt(["yet", "ushers", "held", "each"], { commaAfterPrev: true }),
      bt(["though", "actors", "eyed", "our"], { commaAfterPrev: true }),
      bt(["softly", "lit", "beneath", "that"]),
      bt(["briefly", "seen", "behind", "every"]),
      bt(["calmly", "placed", "near", "one"]),
      bt(["neatly", "staged", "within", "their"]),
    ]),
    5: Object.freeze([
      bt(["while", "the", D, "framed", "this"], { commaAfterPrev: true }),
      bt(["and", "that", D, "echoed", "each"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "shaded", "the"], { commaAfterPrev: true }),
      bt(["though", "each", D, "matched", "one"], { commaAfterPrev: true }),
      bt(["before", "their", D, "flanked", "that"], { commaAfterPrev: true }),
      bt(["once", "this", D, "marked", "our"], { commaAfterPrev: true }),
      bt(["where", "one", D, "greeted", "every"], { commaAfterPrev: true }),
      bt(["until", "every", D, "dimmed", "the"], { commaAfterPrev: true }),
      bt(["as", "the", D, "outlined", "their"], { commaAfterPrev: true }),
      bt(["since", "no", D, "upstaged", "this"], { commaAfterPrev: true }),
      bt(["when", "our", D, "revealed", "each"], { commaAfterPrev: true }),
      bt(["unless", "that", D, "replaced", "one"], { commaAfterPrev: true }),
      bt(["behind", "the", D, "stood", "our"], { startsSentence: true }),
      bt(["beside", "this", D, "lay", "the"], { startsSentence: true }),
      bt(["beneath", "that", D, "rested", "each"], { startsSentence: true }),
      bt(["above", "each", D, "hung", "one"], { startsSentence: true }),
      bt(["near", "our", D, "waited", "their"], { startsSentence: true }),
      bt(["within", "their", D, "gleamed", "every"], { startsSentence: true }),
      bt(["beyond", "one", D, "appeared", "that"], { startsSentence: true }),
      bt(["before", "every", D, "sat", "this"], { startsSentence: true }),
      bt(["the", D, "quietly", "framed", "the"], { startsSentence: true }),
      bt(["that", D, "softly", "echoed", "our"], { startsSentence: true }),
      bt(["this", D, "plainly", "matched", "each"], { startsSentence: true }),
      bt(["each", D, "briefly", "shaded", "no"], { startsSentence: true }),
    ]),
    6: Object.freeze([
      bt(["and", "the", D, "waited", "beside", "this"], { commaAfterPrev: true }),
      bt(["while", "each", D, "rested", "behind", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "gleamed", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "hung", "above", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "stood", "within", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "sat", "near", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "leaned", "beyond", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "paused", "before", "each"], { commaAfterPrev: true }),
      bt(["each", D, "drew", "murmurs", "beside", "the"], { startsSentence: true }),
      bt(["our", D, "kept", "restraint", "behind", "this"], { startsSentence: true }),
      bt(["that", D, "lacked", "urgency", "beneath", "that"], { startsSentence: true }),
      bt(["this", D, "earned", "applause", "near", "each"], { startsSentence: true }),
      bt(["behind", "that", D, "patrons", "studied", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "critics", "noted", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "one", D, "ushers", "pointed", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "their", D, "actors", "eyed", "no"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "players", "held", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "our", D, "viewers", "found", "this"], { startsSentence: true, commaAfter: [2] }),
    ]),
    7: Object.freeze([
      bt(["while", "the", D, "waited", "dimly", "beside", "this"], { commaAfterPrev: true }),
      bt(["and", "each", D, "remained", "quiet", "behind", "that"], { commaAfterPrev: true }),
      bt(["yet", "our", D, "rested", "calmly", "beneath", "the"], { commaAfterPrev: true }),
      bt(["though", "their", D, "hung", "still", "above", "one"], { commaAfterPrev: true }),
      bt(["before", "one", D, "paused", "briefly", "within", "every"], { commaAfterPrev: true }),
      bt(["since", "that", D, "stood", "ready", "near", "our"], { commaAfterPrev: true }),
      bt(["when", "this", D, "shone", "softly", "beyond", "their"], { commaAfterPrev: true }),
      bt(["once", "every", D, "settled", "neatly", "before", "each"], { commaAfterPrev: true }),
      bt(["behind", "our", D, "patrons", "quietly", "viewed", "that"], { startsSentence: true, commaAfter: [2] }),
      bt(["beside", "this", D, "critics", "briefly", "noted", "the"], { startsSentence: true, commaAfter: [2] }),
      bt(["beneath", "that", D, "ushers", "calmly", "held", "this"], { startsSentence: true, commaAfter: [2] }),
      bt(["within", "each", D, "actors", "neatly", "placed", "our"], { startsSentence: true, commaAfter: [2] }),
      bt(["above", "their", D, "players", "softly", "framed", "every"], { startsSentence: true, commaAfter: [2] }),
      bt(["near", "one", D, "viewers", "slowly", "tracked", "their"], { startsSentence: true, commaAfter: [2] }),
      bt(["before", "the", D, "notices", "clearly", "marked", "one"], { startsSentence: true, commaAfter: [2] }),
      bt(["around", "every", D, "reviews", "plainly", "listed", "no"], { startsSentence: true, commaAfter: [2] }),
    ]),
    8: Object.freeze([
      bt(["while", "the", D, "and", "each", D, "framed", "the"], { commaAfterPrev: true }),
      bt(["and", "our", D, "with", "their", D, "flanked", "this"], { commaAfterPrev: true }),
      bt(["yet", "that", D, "and", "this", D, "shaded", "that"], { commaAfterPrev: true }),
      bt(["though", "one", D, "beside", "every", D, "matched", "each"], { commaAfterPrev: true }),
      bt(["before", "this", D, "near", "our", D, "echoed", "one"], { commaAfterPrev: true }),
      bt(["since", "each", D, "under", "that", D, "masked", "their"], { commaAfterPrev: true }),
      bt(["when", "their", D, "above", "the", D, "shielded", "our"], { commaAfterPrev: true }),
      bt(["once", "every", D, "behind", "one", D, "guided", "every"], { commaAfterPrev: true }),
      bt(["after", "the", D, "opened", "our", D, "framed", "each"], { startsSentence: true }),
      bt(["beside", "this", D, "and", "our", D, "stood", "the"], { startsSentence: true }),
      bt(["behind", "that", D, "and", "each", D, "lay", "this"], { startsSentence: true }),
      bt(["beneath", "our", D, "near", "their", D, "rested", "that"], { startsSentence: true }),
      bt(["above", "one", D, "beyond", "every", D, "hung", "our"], { startsSentence: true }),
      bt(["within", "their", D, "below", "this", D, "gleamed", "their"], { startsSentence: true }),
      bt(["near", "every", D, "and", "one", D, "waited", "one"], { startsSentence: true }),
      bt(["before", "the", D, "around", "that", D, "sat", "no"], { startsSentence: true }),
    ]),
  }),
  closingTails: Object.freeze([
    ct(["throughout", "the", "quiet", "final", "act"]),
    ct(["across", "the", "upper", "municipal", "balcony"]),
    ct(["behind", "heavy", "crimson", "velvet", "drapes"]),
    ct(["beneath", "cool", "slate", "stage", "lanterns"]),
    ct(["with", "tidy", "and", "measured", "restraint"]),
    ct(["into", "the", "damp", "evening", "drizzle"]),
    ct(["patrons", "folded", "their", "creased", "playbills"], { startsSentence: true }),
    ct(["our", D, "offered", "no", "second", "encore"], { startsSentence: true }),
    ct(["that", D, "awaited", "intermission", "chimes"], { startsSentence: true }),
    ct(["no", D, "delayed", "the", "curtain"], { startsSentence: true }),
  ]),
});

validateGrammarSpec(PLAYBILL_GRAMMAR_V2);

/** Carrier 0x03 — Theatrical Playbill / Critique (dry municipal arts column). */

import { CARRIER_PLAYBILL } from "../core/crypto";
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
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: { coverText?: string | null; rng?: FillerRng },
  ): string {
    const rng = options?.rng ?? defaultCsprngRng;
    const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
    const body = formatProseParagraphs(words, { rng });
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

/** Carrier 0x02 — Naturalist Field Log (observatory & expedition notebook). */

import { CARRIER_FIELD_LOG } from "../core/crypto";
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
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: { coverText?: string | null; rng?: FillerRng },
  ): string {
    const rng = options?.rng ?? defaultCsprngRng;
    const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
    const body = formatProseParagraphs(words, { rng });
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

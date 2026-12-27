/** Carrier 0x05 — Inventory Manifest / Errata Slip (warehouse audit addendum). */

import { CARRIER_MANIFEST } from "../core/crypto";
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
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: { coverText?: string | null; rng?: FillerRng },
  ): string {
    const rng = options?.rng ?? defaultCsprngRng;
    const words = weaveTokens(slotMap, _OPENING_SEEDS, _CLAUSES, rng);
    const body = formatProseParagraphs(words, { rng });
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

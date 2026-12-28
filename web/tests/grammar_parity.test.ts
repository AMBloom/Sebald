import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { CORRESPONDENCE_GRAMMAR_V2 } from "../src/carriers/correspondence";
import { CULINARY_GRAMMAR_V2 } from "../src/carriers/culinary";
import { FIELD_LOG_GRAMMAR_V2 } from "../src/carriers/field_log";
import { encodeWithCarrier } from "../src/carriers/index";
import { MANIFEST_GRAMMAR_V2 } from "../src/carriers/manifest";
import { PLAYBILL_GRAMMAR_V2 } from "../src/carriers/playbill";
import {
  type CarrierGrammarSpec,
  DECOY_SLOT,
  NEUTRAL_GRAMMAR_V2,
  PROTOCOL_VERSION_V2,
  bt,
  ct,
  decodeDispatch,
  extractDispatchBody,
  isDeterminer,
  isFunctionWord,
  isPreposition,
  tokenize,
  validateGrammarSpec,
} from "../src/core/index";
import { spyFastKdf } from "./helpers/fast_kdf";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pythonBin = path.resolve(__dirname, "../../.venv/bin/python");

const TS_SPECS: readonly CarrierGrammarSpec[] = [
  NEUTRAL_GRAMMAR_V2,
  CORRESPONDENCE_GRAMMAR_V2,
  FIELD_LOG_GRAMMAR_V2,
  PLAYBILL_GRAMMAR_V2,
  CULINARY_GRAMMAR_V2,
  MANIFEST_GRAMMAR_V2,
];

function normalizeSpec(spec: CarrierGrammarSpec) {
  const normTpl = (t: {
    tokens: readonly string[];
    startsSentence: boolean;
    commaAfter: readonly number[];
    commaAfterPrev: boolean;
  }) => ({
    tokens: [...t.tokens],
    starts_sentence: t.startsSentence,
    comma_after: [...t.commaAfter],
    comma_after_prev: t.commaAfterPrev,
  });

  const bridges: Record<string, ReturnType<typeof normTpl>[]> = {};
  for (const key of Object.keys(spec.bridges).sort()) {
    bridges[key] = spec.bridges[Number(key)]!.map(normTpl);
  }
  return {
    carrier_id: spec.carrierId,
    slug: spec.slug,
    openings: spec.openings.map(normTpl),
    bridges,
    closing_tails: spec.closingTails.map(normTpl),
  };
}

describe("Python <-> TypeScript GRAMMAR_V2 Parity & Validation", () => {
  it("matches Python GRAMMAR_V2 specs exactly across all 6 built-in carriers", () => {
    const pyScript = [
      "import json, sys",
      "from sebald_core.filler import NEUTRAL_GRAMMAR_V2",
      "from sebald_carriers import correspondence, field_log, playbill, culinary, manifest",
      "def norm_tpl(t):",
      "    return {'tokens': list(t.tokens), 'starts_sentence': t.starts_sentence, 'comma_after': list(t.comma_after), 'comma_after_prev': t.comma_after_prev}",
      "def norm_spec(s):",
      "    return {'carrier_id': s.carrier_id, 'slug': s.slug, 'openings': [norm_tpl(t) for t in s.openings], 'bridges': {str(k): [norm_tpl(t) for t in v] for k, v in sorted(s.bridges.items())}, 'closing_tails': [norm_tpl(t) for t in s.closing_tails]}",
      "specs = [NEUTRAL_GRAMMAR_V2, correspondence.GRAMMAR_V2, field_log.GRAMMAR_V2, playbill.GRAMMAR_V2, culinary.GRAMMAR_V2, manifest.GRAMMAR_V2]",
      "sys.stdout.write(json.dumps([norm_spec(s) for s in specs]))",
    ].join("\n");

    const raw = execFileSync(pythonBin, ["-c", pyScript], { encoding: "utf-8" });
    const pySpecs = JSON.parse(raw) as ReturnType<typeof normalizeSpec>[];

    expect(pySpecs.length).toBe(6);
    for (let i = 0; i < TS_SPECS.length; i++) {
      const tsSpec = normalizeSpec(TS_SPECS[i]!);
      expect(tsSpec, tsSpec.slug).toEqual(pySpecs[i]);
    }
  });

  it("validates all 6 TS specs and rejects malformed grammar templates", () => {
    for (const spec of TS_SPECS) {
      expect(() => validateGrammarSpec(spec)).not.toThrow();
    }

    const validBridges: Record<number, readonly ReturnType<typeof bt>[]> = {
      2: [bt(["beside", "the"])],
      3: [bt(["resting", "beside", "the"])],
      4: [bt(["the", DECOY_SLOT, "held", "this"])],
      5: [bt(["beside", "the", DECOY_SLOT, "stood", "our"])],
      6: [bt(["and", "the", DECOY_SLOT, "remained", "beside", "this"])],
      7: [bt(["while", "the", DECOY_SLOT, "rested", "quietly", "beside", "this"])],
      8: [bt(["while", "the", DECOY_SLOT, "and", "each", DECOY_SLOT, "bordered", "the"])],
    };

    const makeSpec = (overrides: Partial<CarrierGrammarSpec>): CarrierGrammarSpec => ({
      carrierId: 0x00,
      slug: "bad-spec",
      openings: [bt(["within", "the", DECOY_SLOT, "sat", "this"])],
      bridges: validBridges,
      closingTails: [ct(["beside", "the", "north", "archive", "window"])],
      ...overrides,
    });

    // Bare 'a' before [DECOY]
    expect(() =>
      validateGrammarSpec(
        makeSpec({ openings: [bt(["within", "a", DECOY_SLOT, "sat", "this"])] }),
      ),
    ).toThrow(/bare 'a'/);

    // Bare 'an' before [CODEWORD]
    expect(() =>
      validateGrammarSpec(
        makeSpec({ bridges: { ...validBridges, 2: [bt(["beside", "an"])] } }),
      ),
    ).toThrow(/bare 'an'/);

    // Subjectless PREP DET [DECOY] <non-locative verb>
    expect(() =>
      validateGrammarSpec(
        makeSpec({ openings: [bt(["within", "the", DECOY_SLOT, "checked", "this"])] }),
      ),
    ).toThrow(/subjectless PREP DET/);

    // Bare finite verb starting non-sentence-starting closing tail
    expect(() =>
      validateGrammarSpec(
        makeSpec({ closingTails: [ct(["remained", "quiet", "until", "dusk"])] }),
      ),
    ).toThrow(/bare finite verb/);

    // Numeral-ending closing tail (dangling determiner/numeral)
    expect(() =>
      validateGrammarSpec(
        makeSpec({ closingTails: [ct(["inside", "the", "archive", "volume", "two"])] }),
      ),
    ).toThrow(/dangling function word/);

    // Contiguous literal run >= 5 on bridge length >= 5
    expect(() =>
      validateGrammarSpec(
        makeSpec({
          bridges: {
            ...validBridges,
            6: [bt([DECOY_SLOT, "quietly", "filed", "records", "beside", "this"])],
          },
        }),
      ),
    ).toThrow(/contiguous literal run >= 5/);
  });
});

describe("TS 0x21 Dispatch Grammar Quality Audit", () => {
  beforeEach(() => {
    spyFastKdf();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("emits zero non-function 5-gram repeats and zero determiner/preposition/article violations across all 6 carriers x 4 buckets", async () => {
    const samples: readonly (readonly [number, string])[] = [
      [32, "Desk note: seal verified."],
      [64, "Archival note: " + "x".repeat(40)],
      [128, "Observatory dispatch: " + "y".repeat(90)],
      [256, "V.F.D. maximum tier record: " + "z".repeat(210)],
    ];

    for (const spec of TS_SPECS) {
      for (const [bucketSize, plaintext] of samples) {
        const encoded = await encodeWithCarrier(plaintext, `audit-${spec.slug}-${bucketSize}`, {
          formatSelector: spec.slug,
          bucketOverride: bucketSize,
        });
        expect(encoded.version).toBe(PROTOCOL_VERSION_V2);

        const body = extractDispatchBody(encoded.dispatchText);
        const tokens = tokenize(body);

        // Zero consecutive determiners or prepositions
        for (let i = 1; i < tokens.length; i++) {
          const prev = tokens[i - 1]!;
          const cur = tokens[i]!;
          expect(
            isDeterminer(prev) && isDeterminer(cur),
            `${spec.slug}/${bucketSize}: consecutive determiners '${prev} ${cur}'`,
          ).toBe(false);
          expect(
            isPreposition(prev) && isPreposition(cur),
            `${spec.slug}/${bucketSize}: consecutive prepositions '${prev} ${cur}'`,
          ).toBe(false);
          expect(
            prev === "a" || prev === "an",
            `${spec.slug}/${bucketSize}: unexpected bare article '${prev}'`,
          ).toBe(false);
        }

        // Zero repeated non-function 5-grams
        const seen = new Set<string>();
        for (let i = 0; i <= tokens.length - 5; i++) {
          const gram = tokens.slice(i, i + 5);
          if (gram.every((w) => isFunctionWord(w))) {
            continue;
          }
          const key = gram.join(" ");
          expect(
            seen.has(key),
            `${spec.slug}/${bucketSize}: repeated non-function 5-gram '${key}'`,
          ).toBe(false);
          seen.add(key);
        }

        // Round-trip decode verification
        const decoded = await decodeDispatch(
          encoded.dispatchText,
          `audit-${spec.slug}-${bucketSize}`,
        );
        expect(decoded.plaintext).toBe(plaintext);
        expect(decoded.preamble.version).toBe(PROTOCOL_VERSION_V2);
        expect(decoded.bucketSize).toBe(bucketSize);
      }
    }
  });
});

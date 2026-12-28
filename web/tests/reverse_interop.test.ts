import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

import { encodeWithCarrier } from "../src/carriers/index";
import {
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  extractDispatchBody,
  tokenize,
} from "../src/core/index";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pythonBin = path.resolve(__dirname, "../../.venv/bin/python");

function buildCustomCover(wordCount: number): string {
  const sentences = [
    '🔒 "Archive" clerk noted the ledger remained quiet beside the east window.',
    "BRASS lanterns burned steadily along the north gallery throughout dusk.",
    "Observers sketched coastal tides inside unbleached linen notebooks.",
    "Duplicate receipts awaited formal stamping near the oak cabinet.",
  ];
  const parts: string[] = [];
  let i = 0;
  while (tokenize(parts.join(" ")).length < wordCount) {
    parts.push(sentences[i % sentences.length]!);
    i += 1;
  }
  return parts.join("\n\n");
}

interface PyDecodeInput {
  readonly name: string;
  readonly dispatch_text: string;
  readonly passphrase: string;
  readonly expected_plaintext: string;
  readonly expected_version: number;
  readonly expected_carrier_id: number;
  readonly expected_bucket_size: number;
}

describe("Reverse Interop: TS (Real RFC 9106 Argon2id) -> Python 0x21 & 0x20", () => {
  it("decodes TS-encoded 0x21 built-in carriers and 0x20 Custom Cover in Python", async () => {
    const customCover = buildCustomCover(600);
    const multibyte64 = "Archival note: naïve café — 記録 🔒";
    const exact128 =
      "Observatory dispatch note: " +
      "b".repeat(128 - "Observatory dispatch note: ".length);
    const exact256 =
      "V.F.D. archive record: " +
      "c".repeat(256 - "V.F.D. archive record: ".length);

    const cases: Array<{
      name: string;
      plaintext: string;
      passphrase: string;
      carrier: string;
      coverText?: string;
    }> = [
      { name: "neutral_32_empty", plaintext: "", passphrase: "rev-empty-pw", carrier: "neutral" },
      { name: "correspondence_64_utf8", plaintext: multibyte64, passphrase: "rev-corr-pw", carrier: "correspondence" },
      { name: "field_log_32", plaintext: "Steady north wind.", passphrase: "rev-field-pw", carrier: "field-log" },
      { name: "playbill_128", plaintext: exact128, passphrase: "rev-play-pw", carrier: "playbill" },
      { name: "culinary_32", plaintext: "Warm stoneware first.", passphrase: "rev-cul-pw", carrier: "culinary" },
      { name: "manifest_256", plaintext: exact256, passphrase: "rev-man-pw", carrier: "manifest" },
      {
        name: "custom_32_emoji",
        plaintext: "Custom cover intact.",
        passphrase: "rev-custom-pw",
        carrier: "custom",
        coverText: customCover,
      },
    ];

    const payload: PyDecodeInput[] = [];
    for (const c of cases) {
      const encoded = await encodeWithCarrier(c.plaintext, c.passphrase, {
        formatSelector: c.carrier,
        coverText: c.coverText ?? null,
      });
      const expectedVersion =
        c.carrier === "custom" ? PROTOCOL_VERSION_V1 : PROTOCOL_VERSION_V2;
      expect(encoded.version, c.name).toBe(expectedVersion);

      payload.push({
        name: c.name,
        dispatch_text: encoded.dispatchText,
        passphrase: c.passphrase,
        expected_plaintext: c.plaintext,
        expected_version: expectedVersion,
        expected_carrier_id: encoded.carrierId,
        expected_bucket_size: encoded.bucketSize,
      });

      if (encoded.carrierId >= 0x01 && encoded.carrierId <= 0x05) {
        payload.push({
          name: `${c.name}_body_only`,
          dispatch_text: extractDispatchBody(encoded.dispatchText),
          passphrase: c.passphrase,
          expected_plaintext: c.plaintext,
          expected_version: expectedVersion,
          expected_carrier_id: encoded.carrierId,
          expected_bucket_size: encoded.bucketSize,
        });
      }
    }

    // Pass JSON over stdin (never CLI argv) to avoid leaking secrets in process listings.
    const pyScript = [
      "import json, sys",
      "from sebald_core.stego import decode_dispatch",
      "items = json.loads(sys.stdin.read())",
      "results = []",
      "for item in items:",
      "    dec = decode_dispatch(item['dispatch_text'], item['passphrase'])",
      "    results.append({",
      "        'name': item['name'],",
      "        'plaintext': dec.plaintext,",
      "        'version': dec.preamble.version,",
      "        'carrier_id': dec.preamble.carrier_id,",
      "        'bucket_size': dec.bucket_size,",
      "    })",
      "sys.stdout.write(json.dumps(results))",
    ].join("\n");

    const rawOut = execFileSync(pythonBin, ["-c", pyScript], {
      input: JSON.stringify(payload),
      encoding: "utf-8",
      timeout: 30000,
    });
    const results = JSON.parse(rawOut) as Array<{
      name: string;
      plaintext: string;
      version: number;
      carrier_id: number;
      bucket_size: number;
    }>;

    expect(results.length).toBe(payload.length);
    for (let i = 0; i < payload.length; i++) {
      const expected = payload[i]!;
      const actual = results[i]!;
      expect(actual.name).toBe(expected.name);
      expect(actual.plaintext, expected.name).toBe(expected.expected_plaintext);
      expect(actual.version, expected.name).toBe(expected.expected_version);
      expect(actual.carrier_id, expected.name).toBe(expected.expected_carrier_id);
      expect(actual.bucket_size, expected.name).toBe(expected.expected_bucket_size);
    }
  }, 60000);
});

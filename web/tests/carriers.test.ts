import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  encodeWithCarrier,
  listCarriers,
  resolveCarrier,
} from "../src/carriers/index";
import {
  BudgetError,
  ConfigError,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  decodeDispatch,
  extractDispatchBody,
  tokenize,
} from "../src/core/index";
import { spyFastKdf } from "./helpers/fast_kdf";

function buildCover(wordCount: number): string {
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

describe("All 7 Media-Format Carriers", () => {
  beforeEach(() => {
    spyFastKdf();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("registers all 7 carriers and resolves by slug and hex ID", () => {
    const carriers = listCarriers();
    expect(carriers.length).toBe(7);
    expect(resolveCarrier("correspondence").info.carrierId).toBe(0x01);
    expect(resolveCarrier("0XFE").info.carrierId).toBe(0xfe);
    expect(() => resolveCarrier("nonexistent")).toThrow(ConfigError);
    expect(() => resolveCarrier("0x99")).toThrow(ConfigError);
  });

  it("round-trips every carrier including body-only variants for framed formats", async () => {
    const customCover = buildCover(560);
    for (const carrier of listCarriers()) {
      const encoded = await encodeWithCarrier(
        `Carrier check: ${carrier.info.slug}.`,
        "carrier-passphrase",
        {
          formatSelector: carrier.info.slug,
          coverText: carrier.info.requiresCoverText ? customCover : null,
        },
      );
      const expectedVersion =
        carrier.info.carrierId === 0xfe
          ? PROTOCOL_VERSION_V1
          : PROTOCOL_VERSION_V2;
      expect(encoded.carrierId).toBe(carrier.info.carrierId);
      expect(encoded.version).toBe(expectedVersion);

      const decoded = await decodeDispatch(
        encoded.dispatchText,
        "carrier-passphrase",
      );
      expect(decoded.plaintext).toBe(`Carrier check: ${carrier.info.slug}.`);
      expect(decoded.preamble.carrierId).toBe(carrier.info.carrierId);
      expect(decoded.preamble.version).toBe(expectedVersion);

      if (carrier.info.carrierId >= 0x01 && carrier.info.carrierId <= 0x05) {
        const bodyOnly = extractDispatchBody(encoded.dispatchText);
        const bodyDecoded = await decodeDispatch(bodyOnly, "carrier-passphrase");
        expect(bodyDecoded.plaintext).toBe(
          `Carrier check: ${carrier.info.slug}.`,
        );
      }
    }
  });

  it("preserves emoji, punctuation, and capitalization in Custom Cover mode", async () => {
    const cover = buildCover(560);
    const encoded = await encodeWithCarrier("Custom emoji check.", "custom-pw", {
      formatSelector: "custom",
      coverText: cover,
    });
    expect(encoded.dispatchText).toContain("🔒");
    expect(encoded.dispatchText).toContain('"');
    const decoded = await decodeDispatch(encoded.dispatchText, "custom-pw");
    expect(decoded.plaintext).toBe("Custom emoji check.");
  });

  it("throws actionable BudgetError with available_words and required_words when cover is short", async () => {
    const shortCover = "Too short archival cover text with only a few words.";
    await expect(
      encodeWithCarrier("Short cover.", "pw", {
        formatSelector: "custom",
        coverText: shortCover,
      }),
    ).rejects.toThrow(BudgetError);

    try {
      await encodeWithCarrier("Short cover.", "pw", {
        formatSelector: "custom",
        coverText: shortCover,
      });
    } catch (err) {
      expect(err).toBeInstanceOf(BudgetError);
      expect((err as Error).message).toMatch(/available_words=\d+/);
      expect((err as Error).message).toMatch(/required_words=\d+/);
    }
  });

  it("enforces coverText presence rules", async () => {
    await expect(
      encodeWithCarrier("Missing cover.", "pw", { formatSelector: "custom" }),
    ).rejects.toThrow(ConfigError);

    await expect(
      encodeWithCarrier("Forbidden v2 custom.", "pw", {
        formatSelector: "custom",
        coverText: buildCover(560),
        version: PROTOCOL_VERSION_V2,
      }),
    ).rejects.toThrow(ConfigError);

    await expect(
      encodeWithCarrier("Unexpected cover.", "pw", {
        formatSelector: "neutral",
        coverText: "Not allowed here.",
      }),
    ).rejects.toThrow(ConfigError);
  });
});

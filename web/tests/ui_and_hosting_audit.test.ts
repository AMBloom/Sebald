import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

import {
  BODY_END_MARKER,
  BODY_START_MARKER,
  buildMarkdownExport,
  buildPrintableHtml,
  countCoverWords,
  countUtf8Bytes,
  escapeHtml,
  extractDispatchBody,
} from "../src/ui/helpers";
import type { EncodeResultPayload } from "../src/worker/protocol";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const webDir = path.resolve(__dirname, "..");
const repoRoot = path.resolve(webDir, "..");

function walkFiles(dir: string): string[] {
  const results: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...walkFiles(full));
    } else if (entry.isFile()) {
      results.push(full);
    }
  }
  return results;
}

const SAMPLE_RESULT: EncodeResultPayload = {
  dispatch_text: [
    "MEMORANDUM // V.F.D.",
    BODY_START_MARKER,
    "The archival ledger <remained> dry & intact.",
    BODY_END_MARKER,
    "FILED.",
  ].join("\n"),
  telemetry: {
    protocol_version: 0x21,
    protocol_hex: "0x21",
    bucket_size: 32,
    bucket_name: "Micro",
    carrier_id: 0x01,
    carrier_hex: "0x01",
    carrier_slug: "correspondence",
    carrier_name: "Archival Correspondence",
    preamble_slot_count: 14,
    payload_slot_count: 46,
    total_slots: 60,
    total_tokens: 360,
  },
  slot_map: {
    preamble_positions: [],
    payload_positions: [],
    highlight_spans: [],
  },
};

describe("UI Pure Helpers", () => {
  it("counts UTF-8 bytes accurately for ASCII and multibyte text", () => {
    expect(countUtf8Bytes("")).toBe(0);
    expect(countUtf8Bytes("hello")).toBe(5);
    expect(countUtf8Bytes("é")).toBe(2);
    expect(countUtf8Bytes("V.F.D. — café")).toBe(16);
  });

  it("counts Custom Cover words matching normalization rules", () => {
    expect(countCoverWords("")).toBe(0);
    expect(countCoverWords("   \u200b\u00ad   ")).toBe(0);
    expect(countCoverWords("One, two—three; four-five!")).toBe(5);
    expect(countCoverWords("“Archival” [folio] ... ledger.")).toBe(3);
  });

  it("extracts framed dispatch body cleanly and rejects malformed markers", () => {
    const framed = extractDispatchBody(SAMPLE_RESULT.dispatch_text);
    expect(framed.framed).toBe(true);
    expect(framed.body).toBe("The archival ledger <remained> dry & intact.");

    const unframed = extractDispatchBody("Plain unframed archival prose.");
    expect(unframed.framed).toBe(false);
    expect(unframed.body).toBe("Plain unframed archival prose.");

    const missingEnd = extractDispatchBody(`${BODY_START_MARKER}\nhello`);
    expect(missingEnd.framed).toBe(false);

    const duplicateStart = extractDispatchBody(
      `${BODY_START_MARKER}\n${BODY_START_MARKER}\nhi\n${BODY_END_MARKER}`,
    );
    expect(duplicateStart.framed).toBe(false);

    const reversed = extractDispatchBody(
      `${BODY_END_MARKER}\nhi\n${BODY_START_MARKER}`,
    );
    expect(reversed.framed).toBe(false);
  });

  it("escapes HTML special characters and builds safe exports", () => {
    expect(escapeHtml(`<script>alert("x&'y")</script>`)).toBe(
      "&lt;script&gt;alert(&quot;x&amp;&#39;y&quot;)&lt;/script&gt;",
    );

    const md = buildMarkdownExport(SAMPLE_RESULT);
    expect(md).toContain("# V.F.D. Archival Dispatch");
    expect(md).toContain("- **Protocol:** `0x21`");
    expect(md).toContain("Archival Correspondence (`0x01`)");
    expect(md).toContain("Micro (32 B)");
    expect(md).toContain("60 (14 preamble / 46 payload)");
    expect(md).toContain(SAMPLE_RESULT.dispatch_text);

    const html = buildPrintableHtml(SAMPLE_RESULT);
    expect(html).toContain("<!DOCTYPE html>");
    expect(html).toContain("<strong>Protocol</strong>0x21");
    expect(html).toContain("The archival ledger &lt;remained&gt; dry &amp; intact.");
    expect(html).not.toContain("<remained>");
    expect(html).toContain("Sebald 2.0 Static Archive");
    expect(html).not.toContain("http://");
    expect(html).not.toContain("https://");
  });
});

describe("Source Asset Security Audit", () => {
  it("enforces offline, zero-secret-storage, and CSP hygiene across web/index.html and web/src/", () => {
    const indexPath = path.join(webDir, "index.html");
    const srcFiles = walkFiles(path.join(webDir, "src"));
    const allFiles = [indexPath, ...srcFiles];
    expect(allFiles.length).toBeGreaterThan(5);

    for (const file of allFiles) {
      const text = fs.readFileSync(file, "utf-8");
      const rel = path.relative(repoRoot, file);
      expect(text, `http:// found in ${rel}`).not.toContain("http://");
      expect(text, `https:// found in ${rel}`).not.toContain("https://");
      expect(
        /(?:src|href|url\()\s*['"]?\/\//i.test(text),
        `protocol-relative URL found in ${rel}`,
      ).toBe(false);
      expect(text, `sessionStorage found in ${rel}`).not.toContain(
        "sessionStorage",
      );
      expect(
        /\bfetch\s*\(/.test(text),
        `fetch() call found in ${rel}`,
      ).toBe(false);
      expect(
        /\bMath\.random\s*\(/.test(text),
        `Math.random() call found in ${rel}`,
      ).toBe(false);
      expect(
        /\.(?:innerHTML|outerHTML|insertAdjacentHTML)\b/.test(text),
        `unsafe HTML injection API found in ${rel}`,
      ).toBe(false);
    }

    const indexHtml = fs.readFileSync(indexPath, "utf-8");
    expect(indexHtml).toContain('id="btn-copy-body"');
    expect(indexHtml).toContain('id="passphrase-strength"');
    expect(indexHtml).toContain('id="allow-weak-passphrase"');
    expect(indexHtml).toContain('id="tele-protocol"');
    expect(indexHtml).toContain('id="dec-tele-protocol"');
    expect(indexHtml).toContain(
      "Note: Custom Cover (0xFE) preserves user prose via wire version 0x20 positional weaving over lexicon_v1 rather than 0x21 grammatical blending.",
    );
    expect(indexHtml).toContain(">v1.2.0<");
    expect(indexHtml).toContain("100% Client-Side");
    const passwordInputs =
      indexHtml.match(/<input\b[^>]*type="password"[^>]*>/g) ?? [];
    expect(passwordInputs.length).toBe(2);
    for (const tag of passwordInputs) {
      expect(tag).toContain('autocomplete="off"');
    }

    const mainTs = fs.readFileSync(path.join(webDir, "src/main.ts"), "utf-8");
    expect(mainTs).toContain('CLIENT_VERSION = "1.2.0"');
    expect(mainTs).toContain("Array.from(");
    expect(mainTs).toContain("createTextNode");
    expect(mainTs).toContain("btn-copy-body");
    expect(mainTs).toContain("dispose()");

    const storageCalls = Array.from(
      mainTs.matchAll(/localStorage\.\w+\(([^)]*)\)/g),
    );
    expect(storageCalls.length).toBeGreaterThanOrEqual(2);
    for (const match of storageCalls) {
      expect(match[1]).toContain("THEME_STORAGE_KEY");
    }

    const stylesCss = fs.readFileSync(
      path.join(webDir, "src/styles.css"),
      "utf-8",
    );
    expect(
      /\[hidden\]\s*\{\s*display\s*:\s*none\s*!important\s*;\s*\}/.test(
        stylesCss,
      ),
    ).toBe(true);
  });
});

describe("Firebase Hosting Configuration Audit", () => {
  it("enforces strict CSP, cache headers, and security headers in firebase.json", () => {
    const firebasePath = path.join(repoRoot, "firebase.json");
    expect(fs.existsSync(firebasePath)).toBe(true);

    interface HeaderEntry {
      key: string;
      value: string;
    }
    interface HeaderRule {
      source: string;
      headers: HeaderEntry[];
    }
    interface FirebaseConfig {
      hosting: {
        public: string;
        ignore: string[];
        headers: HeaderRule[];
      };
    }

    const config = JSON.parse(
      fs.readFileSync(firebasePath, "utf-8"),
    ) as FirebaseConfig;
    expect(config.hosting.public).toBe("web/dist");
    expect(config.hosting.ignore).toContain("**/node_modules/**");

    const findHeaders = (source: string): Map<string, string> => {
      const rule = config.hosting.headers.find((r) => r.source === source);
      expect(rule, `Missing header rule for ${source}`).toBeDefined();
      return new Map(rule!.headers.map((h) => [h.key, h.value]));
    };

    const assetsHeaders = findHeaders("/assets/**");
    expect(assetsHeaders.get("Cache-Control")).toContain("immutable");

    const indexHeaders = findHeaders("/index.html");
    expect(indexHeaders.get("Cache-Control")).toBe("no-cache");

    const globalHeaders = findHeaders("**");
    const csp = globalHeaders.get("Content-Security-Policy") ?? "";
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("script-src 'self' 'wasm-unsafe-eval'");
    expect(csp).toContain("worker-src 'self'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(globalHeaders.get("X-Content-Type-Options")).toBe("nosniff");
    expect(globalHeaders.get("Referrer-Policy")).toBe("no-referrer");
    expect(globalHeaders.get("Permissions-Policy")).toBe(
      "camera=(), microphone=(), geolocation=()",
    );
    expect(globalHeaders.get("Permissions-Policy")).not.toContain(
      "interest-cohort",
    );
  });
});

describe("Compiled web/dist/ Bundle Audit", () => {
  it("contains zero external URLs, zero fetch(), and emits a same-origin worker chunk", () => {
    const distDir = path.join(webDir, "dist");
    expect(
      fs.existsSync(distDir),
      "web/dist/ missing — run `npm run build` before `npm test`",
    ).toBe(true);

    const files = walkFiles(distDir);
    expect(files.length).toBeGreaterThan(2);

    const workerChunks: string[] = [];
    for (const file of files) {
      const text = fs.readFileSync(file, "utf-8");
      const rel = path.relative(repoRoot, file);
      expect(text, `http:// found in ${rel}`).not.toContain("http://");
      expect(text, `https:// found in ${rel}`).not.toContain("https://");
      expect(
        /(?:src|href|url\()\s*['"]?\/\//i.test(text),
        `protocol-relative URL found in ${rel}`,
      ).toBe(false);
      expect(text, `sessionStorage found in ${rel}`).not.toContain(
        "sessionStorage",
      );
      expect(
        /\bfetch\s*\(/.test(text),
        `fetch() call found in ${rel}`,
      ).toBe(false);
      expect(
        /\bMath\.random\s*\(/.test(text),
        `Math.random() call found in ${rel}`,
      ).toBe(false);

      if (rel.includes("sebald.worker") && rel.endsWith(".js")) {
        workerChunks.push(rel);
      }
    }

    expect(
      workerChunks.length,
      "Expected same-origin sebald.worker-*.js chunk in web/dist/assets/",
    ).toBeGreaterThanOrEqual(1);
  });
});

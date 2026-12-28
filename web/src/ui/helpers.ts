/**
 * Pure, DOM-independent UI helpers for the Sebald 2.0 static Dispatch Desk.
 */

import type { EncodeResultPayload } from "../worker/protocol";

export const THEME_STORAGE_KEY = "vfd-theme";
export const MAX_PLAINTEXT_BYTES = 256;
export const BUCKET_TIERS = [32, 64, 128, 256] as const;
export const BODY_START_MARKER = "--- BEGIN DISPATCH BODY ---";
export const BODY_END_MARKER = "--- END DISPATCH BODY ---";

const _textEncoder = new TextEncoder();

export interface ExtractedDispatchBody {
  readonly framed: boolean;
  readonly body: string;
}

/** Return the UTF-8 byte length of ``text``. */
export function countUtf8Bytes(text: string): number {
  return _textEncoder.encode(text).length;
}

/**
 * Count canonicalizable words in user-supplied Custom Cover prose (0xFE).
 * Mirrors the normalization rule in ``sebald_web/static/app.js``.
 */
export function countCoverWords(text: string): number {
  const normalized = text
    .normalize("NFKC")
    .replace(/[\u00ad\u200b\u200c\u200d\ufeff]/g, "")
    .replace(/[\u2010-\u2015\u2212-]+/g, " ")
    .trim();
  if (!normalized) {
    return 0;
  }
  let count = 0;
  for (const raw of normalized.split(/\s+/)) {
    const cleaned = raw.replace(/^[\p{P}\p{S}]+|[\p{P}\p{S}]+$/gu, "");
    if (cleaned.length > 0) {
      count += 1;
    }
  }
  return count;
}

/**
 * Extract the framed dispatch body between ``BEGIN`` and ``END`` markers.
 * Returns ``framed: false`` for unframed carriers or malformed markers.
 */
export function extractDispatchBody(text: string): ExtractedDispatchBody {
  const lines = text.split(/\r?\n/);
  const startIndices: number[] = [];
  const endIndices: number[] = [];
  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    if (line === undefined) {
      continue;
    }
    const trimmed = line.trim();
    if (trimmed === BODY_START_MARKER) {
      startIndices.push(i);
    }
    if (trimmed === BODY_END_MARKER) {
      endIndices.push(i);
    }
  }
  const start = startIndices[0];
  const end = endIndices[0];
  if (
    startIndices.length === 1 &&
    endIndices.length === 1 &&
    start !== undefined &&
    end !== undefined &&
    end > start
  ) {
    return {
      framed: true,
      body: lines.slice(start + 1, end).join("\n"),
    };
  }
  return { framed: false, body: text };
}

/** Escape HTML special characters for safe static document generation. */
export function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/** Build a Markdown export for a sealed dispatch. */
export function buildMarkdownExport(result: EncodeResultPayload): string {
  const t = result.telemetry;
  return [
    "# V.F.D. Archival Dispatch",
    "",
    `- **Protocol:** \`${t.protocol_hex}\``,
    `- **Carrier:** ${t.carrier_name} (\`${t.carrier_hex}\`)`,
    `- **Bucket:** ${t.bucket_name} (${t.bucket_size} B)`,
    `- **Slots:** ${t.total_slots} (${t.preamble_slot_count} preamble / ${t.payload_slot_count} payload)`,
    `- **Tokens:** ${t.total_tokens}`,
    "",
    "---",
    "",
    result.dispatch_text,
    "",
  ].join("\n");
}

/** Build a self-contained offline printable Folio HTML card. */
export function buildPrintableHtml(result: EncodeResultPayload): string {
  const t = result.telemetry;
  const escapedBody = escapeHtml(result.dispatch_text);
  const escapedProtocol = escapeHtml(t.protocol_hex);
  const escapedCarrier = escapeHtml(`${t.carrier_name} (${t.carrier_hex})`);
  const escapedBucket = escapeHtml(`${t.bucket_name} (${t.bucket_size} B)`);
  const escapedStats = escapeHtml(
    `${t.total_slots} slots (${t.preamble_slot_count} preamble / ${t.payload_slot_count} payload) · ${t.total_tokens} tokens`,
  );

  return [
    "<!DOCTYPE html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    "<title>V.F.D. Folio Dispatch</title>",
    "<style>",
    "body{margin:2rem auto;max-width:740px;padding:0 1.25rem;background:#f5efe4;color:#221d18;font-family:'Iowan Old Style','Palatino Linotype',Georgia,serif;line-height:1.65;}",
    "header{border-bottom:2px solid #221d18;padding-bottom:.75rem;margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:baseline;gap:1rem;}",
    "h1{margin:0;font-size:1.25rem;letter-spacing:.08em;}",
    ".stamp{border:1.5px solid #9b2c2c;color:#9b2c2c;padding:.15rem .5rem;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.7rem;font-weight:700;letter-spacing:.08em;}",
    ".meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:.5rem;margin-bottom:1.25rem;padding:.65rem .8rem;border:1px solid #c9bba1;background:#faf6ee;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.75rem;}",
    ".meta strong{display:block;font-size:.66rem;text-transform:uppercase;color:#6a5f50;letter-spacing:.05em;}",
    "pre{margin:0;white-space:pre-wrap;word-break:break-word;font-family:'Iowan Old Style','Palatino Linotype',Georgia,serif;font-size:1rem;line-height:1.7;padding:1rem;border:1px solid #c9bba1;background:#faf6ee;}",
    "footer{margin-top:1.5rem;padding-top:.6rem;border-top:1px solid #c9bba1;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.7rem;color:#6a5f50;}",
    "@media print{body{background:#ffffff;margin:0;max-width:none;}.meta,pre{background:#ffffff;}}",
    "</style>",
    "</head>",
    "<body>",
    '<header><h1>V.F.D. &mdash; Archival Folio Dispatch</h1><span class="stamp">DISPATCH SEALED</span></header>',
    `<section class="meta"><div><strong>Protocol</strong>${escapedProtocol}</div><div><strong>Carrier</strong>${escapedCarrier}</div><div><strong>Bucket</strong>${escapedBucket}</div><div><strong>Cadence Summary</strong>${escapedStats}</div></section>`,
    `<pre>${escapedBody}</pre>`,
    "<footer>V.F.D. &middot; Sebald 2.0 Static Archive &middot; Offline Folio Card</footer>",
    "</body>",
    "</html>",
  ].join("\n");
}

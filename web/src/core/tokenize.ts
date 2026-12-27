/**
 * Canonical copy-paste-safe normalizer and tokenizer shared by encoder and decoder.
 *
 * ``tokenizeWithSpans()`` uses Unicode code-point indices (matching Python ``str``
 * indexing 1:1 on astral-plane characters such as emoji).
 */

import { SebaldVerificationError } from "./errors";

export const BODY_START_MARKER = "--- BEGIN DISPATCH BODY ---";
export const BODY_END_MARKER = "--- END DISPATCH BODY ---";

export const BODY_START_RE =
  /^\s*-{2,}\s*begin\s+dispatch\s+body\s*-{2,}\s*$/i;
export const BODY_END_RE = /^\s*-{2,}\s*end\s+dispatch\s+body\s*-{2,}\s*$/i;

const _INVISIBLE_RE = /[\u00ad\u200b\u200c\u200d\ufeff]/g;

const _DASH_CHARS: Readonly<Record<string, string>> = {
  "\u2010": "-",
  "\u2011": "-",
  "\u2012": "-",
  "\u2013": "-",
  "\u2014": "-",
  "\u2015": "-",
  "\u2212": "-",
};

const _QUOTE_AND_DASH_CHARS: Readonly<Record<string, string>> = {
  "\u2018": "'",
  "\u2019": "'",
  "\u201a": "'",
  "\u201b": "'",
  "\u2032": "'",
  "\u201c": '"',
  "\u201d": '"',
  "\u201e": '"',
  "\u201f": '"',
  "\u2033": '"',
  ..._DASH_CHARS,
};

// Matches Python's \s (includes Unicode spaces plus C0 FS/GS/RS/US and U+0085).
const _PY_WHITESPACE_CHAR_RE = /^[\s\u0085\u001c-\u001f]$/;
const _PY_WHITESPACE_RUN_RE = /[\s\u0085\u001c-\u001f]+/g;
const _PUNCT_OR_SYMBOL_RE = /^[\p{P}\p{S}]$/u;
const _DASH_RUN_RE = /-+/g;

/** Canonical lowercased token and its exact ``[start, end)`` code-point span. */
export interface TokenSpan {
  readonly token: string;
  readonly start: number;
  readonly end: number;
}

export function translateDashes(text: string): string {
  let out = "";
  for (const ch of text) {
    out += _DASH_CHARS[ch] ?? ch;
  }
  return out;
}

function _translateQuotesAndDashes(text: string): string {
  let out = "";
  for (const ch of text) {
    out += _QUOTE_AND_DASH_CHARS[ch] ?? ch;
  }
  return out;
}

function _isPunctOrSymbol(ch: string): boolean {
  return _PUNCT_OR_SYMBOL_RE.test(ch);
}

function _isChunkDelimiter(ch: string): boolean {
  return ch === "-" || _PY_WHITESPACE_CHAR_RE.test(ch);
}

function _stripEdgePunctAndSymbols(token: string): string {
  const cps = Array.from(token);
  let start = 0;
  let end = cps.length;
  while (start < end && _isPunctOrSymbol(cps[start]!)) {
    start += 1;
  }
  while (end > start && _isPunctOrSymbol(cps[end - 1]!)) {
    end -= 1;
  }
  return cps.slice(start, end).join("");
}

/**
 * Extract the tokenized body between canonical boundary markers when present.
 *
 * - Neither marker present: returns ``text`` unchanged.
 * - Exactly one begin and one end marker in order: returns lines between them.
 * - Malformed, partial, reversed, or duplicate markers: throws
 *   ``SebaldVerificationError("Verification failed.")``.
 */
export function extractDispatchBody(text: string): string {
  const normalizedLinesText = text
    .normalize("NFKC")
    .replace(_INVISIBLE_RE, "")
    .replace(/\r\n/g, "\n")
    .replace(/\r/g, "\n");
  const lines = normalizedLinesText.split("\n");

  const startIndices: number[] = [];
  const endIndices: number[] = [];
  for (let idx = 0; idx < lines.length; idx++) {
    const probe = translateDashes(lines[idx]!);
    if (BODY_START_RE.test(probe)) {
      startIndices.push(idx);
    }
    if (BODY_END_RE.test(probe)) {
      endIndices.push(idx);
    }
  }

  if (startIndices.length === 0 && endIndices.length === 0) {
    return text;
  }

  if (startIndices.length !== 1 || endIndices.length !== 1) {
    throw new SebaldVerificationError();
  }

  const startIdx = startIndices[0]!;
  const endIdx = endIndices[0]!;
  if (endIdx <= startIdx) {
    throw new SebaldVerificationError();
  }

  return lines.slice(startIdx + 1, endIdx).join("\n");
}

/** NFKC-normalize and strip invisible characters prior to span-based cover weaving. */
export function normalizeCoverText(text: string): string {
  return text.normalize("NFKC").replace(_INVISIBLE_RE, "");
}

/** Apply canonical copy-paste normalization matching Python ``normalize_text()``. */
export function normalizeText(text: string): string {
  let normalized = text.normalize("NFKC");
  normalized = normalized.replace(_INVISIBLE_RE, "");
  normalized = _translateQuotesAndDashes(normalized);
  normalized = normalized.replace(_DASH_RUN_RE, " ");
  normalized = normalized.replace(_PY_WHITESPACE_RUN_RE, " ").trim();
  return normalized;
}

/** Normalize and split text into canonical lowercased tokens. */
export function tokenize(text: string): string[] {
  const normalized = normalizeText(text);
  if (normalized === "") {
    return [];
  }

  const tokens: string[] = [];
  for (const raw of normalized.split(" ")) {
    const cleaned = _stripEdgePunctAndSymbols(raw).toLowerCase();
    if (cleaned !== "") {
      tokens.push(cleaned);
    }
  }
  return tokens;
}

/**
 * Return canonical lowercased tokens with exact Unicode code-point spans inside
 * ``normalizeCoverText(text)``.
 *
 * Guarantees ``tokenizeWithSpans(t).map(s => s.token)`` equals ``tokenize(t)``.
 */
export function tokenizeWithSpans(text: string): TokenSpan[] {
  const cleaned = normalizeCoverText(text);
  if (cleaned === "") {
    return [];
  }

  const mapped = _translateQuotesAndDashes(cleaned);
  const cps = Array.from(mapped);
  const spans: TokenSpan[] = [];

  let i = 0;
  while (i < cps.length) {
    while (i < cps.length && _isChunkDelimiter(cps[i]!)) {
      i += 1;
    }
    let start = i;
    while (i < cps.length && !_isChunkDelimiter(cps[i]!)) {
      i += 1;
    }
    let end = i;

    while (start < end && _isPunctOrSymbol(cps[start]!)) {
      start += 1;
    }
    while (end > start && _isPunctOrSymbol(cps[end - 1]!)) {
      end -= 1;
    }

    if (start < end) {
      spans.push({
        token: cps.slice(start, end).join("").toLowerCase(),
        start,
        end,
      });
    }
  }

  return spans;
}

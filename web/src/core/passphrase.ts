/**
 * Zero-dependency offline passphrase strength estimator for Sebald 2.0 (V.F.D.).
 *
 * Mirrors ``src/sebald_core/passphrase.py`` using Unicode code points
 * (``Array.from``) and pure integer arithmetic so classifications and guidance
 * match identically across Python, TypeScript, and the local FastAPI UI.
 * Never echoes the input passphrase or exposes the internal numeric score.
 */

export const WEAK_SCORE_THRESHOLD = 55;

export type PassphraseTier =
  | "empty"
  | "deficient"
  | "marginal"
  | "acceptable"
  | "resolute";

export interface PassphraseAssessment {
  readonly tier: PassphraseTier;
  readonly label: string;
  readonly isWeak: boolean;
  readonly guidance: readonly string[];
}

const _WORD_SPLIT_RE = /[\s\-_./:,;]+/u;
const _YEAR_RE = /(?:19|20)\d{2}/;
const _WHITESPACE_RE = /^\s$/u;
const _UTF8_ENCODER = new TextEncoder();

const _COMMON_EXACT_SET: ReadonlySet<string> = new Set([
  "password",
  "passw0rd",
  "qwerty",
  "azerty",
  "asdfgh",
  "zxcvbn",
  "letmein",
  "welcome",
  "admin",
  "login",
  "master",
  "dragon",
  "monkey",
  "shadow",
  "football",
  "baseball",
  "iloveyou",
  "sunshine",
  "princess",
  "secret",
  "passphrase",
  "sebald",
  "changeme",
  "default",
  "testing",
  "trustno1",
  "123456",
  "1234567",
  "12345678",
  "123456789",
  "000000",
  "111111",
  "654321",
  "987654",
  "correcthorse",
  "correcthorsebatterystaple",
  "abc123",
]);

const _HIGH_RISK_SUBSTRINGS: readonly string[] = [
  "password",
  "passw0rd",
  "passphrase",
  "qwerty",
  "123456",
  "sebald",
  "letmein",
  "admin",
  "welcome",
  "changeme",
  "correcthorse",
];

const _KEYBOARD_ROWS: readonly string[] = [
  "qwertyuiop",
  "asdfghjkl",
  "zxcvbnm",
  "1234567890",
];

const _TIER_LABELS: Readonly<Record<PassphraseTier, string>> = Object.freeze({
  empty: "No Passphrase Recorded",
  deficient: "Insufficient Seal",
  marginal: "Marginal Seal",
  acceptable: "Standard Seal",
  resolute: "Archive-Grade Seal",
});

function _isAsciiLower(ch: string): boolean {
  return ch >= "a" && ch <= "z";
}

function _isAsciiUpper(ch: string): boolean {
  return ch >= "A" && ch <= "Z";
}

function _isAsciiDigit(ch: string): boolean {
  return ch >= "0" && ch <= "9";
}

function _hasRepeatedChar(chars: readonly string[]): boolean {
  for (let i = 0; i < chars.length - 2; i += 1) {
    if (chars[i] === chars[i + 1] && chars[i + 1] === chars[i + 2]) {
      return true;
    }
  }
  return false;
}

function _sliceEquals(
  chars: readonly string[],
  a: number,
  b: number,
  len: number,
): boolean {
  for (let offset = 0; offset < len; offset += 1) {
    if (chars[a + offset] !== chars[b + offset]) {
      return false;
    }
  }
  return true;
}

function _hasRepeatedChunk(chars: readonly string[]): boolean {
  const n = chars.length;
  for (let k = 2; k <= 6; k += 1) {
    if (n < k * 2) {
      break;
    }
    for (let i = 0; i <= n - 2 * k; i += 1) {
      if (_sliceEquals(chars, i, i + k, k)) {
        return true;
      }
    }
    if (n >= k * 3) {
      for (let i = 0; i <= n - k; i += 1) {
        let count = 1;
        let j = i + k;
        while (j <= n - k) {
          if (_sliceEquals(chars, i, j, k)) {
            count += 1;
            if (count >= 3) {
              return true;
            }
            j += k;
          } else {
            j += 1;
          }
        }
      }
    }
  }
  return false;
}

function _hasAsciiOrKeyboardRun(lowered: string): boolean {
  const lchars = Array.from(lowered);
  const n = lchars.length;
  if (n < 4) {
    return false;
  }
  for (let i = 0; i <= n - 4; i += 1) {
    const c0 = lchars[i]!;
    const c1 = lchars[i + 1]!;
    const c2 = lchars[i + 2]!;
    const c3 = lchars[i + 3]!;
    if (
      (_isAsciiLower(c0) || _isAsciiDigit(c0)) &&
      (_isAsciiLower(c1) || _isAsciiDigit(c1)) &&
      (_isAsciiLower(c2) || _isAsciiDigit(c2)) &&
      (_isAsciiLower(c3) || _isAsciiDigit(c3))
    ) {
      const o0 = c0.charCodeAt(0);
      const o1 = c1.charCodeAt(0);
      const o2 = c2.charCodeAt(0);
      const o3 = c3.charCodeAt(0);
      if (
        (o1 - o0 === 1 && o2 - o1 === 1 && o3 - o2 === 1) ||
        (o0 - o1 === 1 && o1 - o2 === 1 && o2 - o3 === 1)
      ) {
        return true;
      }
    }
  }
  for (const row of _KEYBOARD_ROWS) {
    const rev = Array.from(row).reverse().join("");
    for (const target of [row, rev]) {
      for (let i = 0; i <= target.length - 4; i += 1) {
        if (lowered.includes(target.slice(i, i + 4))) {
          return true;
        }
      }
    }
  }
  return false;
}

function _dedupeCap(items: readonly string[], limit = 3): readonly string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of items) {
    if (!seen.has(item)) {
      seen.add(item);
      out.push(item);
      if (out.length >= limit) {
        break;
      }
    }
  }
  return out;
}

/** Assess passphrase strength offline without echoing input or scores. */
export function estimatePassphraseStrength(
  passphrase: string,
): PassphraseAssessment {
  if (typeof passphrase !== "string" || passphrase.trim() === "") {
    return {
      tier: "empty",
      label: _TIER_LABELS.empty,
      isWeak: true,
      guidance: ["Provide a non-empty passphrase."],
    };
  }

  const utf8Len = _UTF8_ENCODER.encode(passphrase).length;
  const chars = Array.from(passphrase);
  const charLen = chars.length;
  const lowered = passphrase.toLowerCase();

  let score = 0;
  const guidance: string[] = [];

  // 1. UTF-8 byte length component
  if (utf8Len < 8) {
    guidance.push("Use at least 16 characters or 4+ distinct words.");
  } else if (utf8Len < 12) {
    score += 8;
    guidance.push("Extend length to 16+ characters or 4+ distinct words.");
  } else if (utf8Len < 16) {
    score += 16;
  } else if (utf8Len < 24) {
    score += 28;
  } else if (utf8Len < 32) {
    score += 38;
  } else {
    score += 46;
  }

  // 2. Diceware-style unique words (code-point length >= 3)
  const seenWords = new Set<string>();
  let totalWordChars = 0;
  for (const token of lowered.split(_WORD_SPLIT_RE)) {
    const tokenLen = Array.from(token).length;
    if (tokenLen >= 3 && !seenWords.has(token)) {
      seenWords.add(token);
      totalWordChars += tokenLen;
    }
  }
  const uniqueWordCount = seenWords.size;

  if (uniqueWordCount >= 4) {
    score += totalWordChars >= 4 * uniqueWordCount ? 28 : 20;
  } else if (uniqueWordCount === 3 && utf8Len < 24) {
    guidance.push("Add a fourth distinct word to strengthen the passphrase.");
  }

  // 3. Character-class diversity (4 classes; whitespace excluded from symbols)
  let hasLower = false;
  let hasUpper = false;
  let hasDigit = false;
  let hasOther = false;
  for (const ch of chars) {
    if (_isAsciiLower(ch)) {
      hasLower = true;
    } else if (_isAsciiUpper(ch)) {
      hasUpper = true;
    } else if (_isAsciiDigit(ch)) {
      hasDigit = true;
    } else if (!_WHITESPACE_RE.test(ch)) {
      hasOther = true;
    }
  }
  const classes =
    Number(hasLower) + Number(hasUpper) + Number(hasDigit) + Number(hasOther);
  if (classes === 2) {
    score += 8;
  } else if (classes === 3) {
    score += 16;
  } else if (classes >= 4) {
    score += 24;
  }

  // 4. Distinct character ratio (code-point based, integer arithmetic)
  const uniqueChars = new Set(chars).size;
  const ratioPct = Math.floor((uniqueChars * 100) / Math.max(1, charLen));
  if (ratioPct >= 70) {
    score += 6;
  } else if (ratioPct < 40 && charLen >= 6) {
    score -= 15;
    guidance.push("Avoid repeating the same characters or patterns.");
  }

  // 5. Scoped common-string penalty
  let alphaOnly = "";
  let alnumOnly = "";
  for (const ch of Array.from(lowered)) {
    if (_isAsciiLower(ch)) {
      alphaOnly += ch;
      alnumOnly += ch;
    } else if (_isAsciiDigit(ch)) {
      alnumOnly += ch;
    }
  }
  if (
    _COMMON_EXACT_SET.has(alphaOnly) ||
    _COMMON_EXACT_SET.has(alnumOnly) ||
    ((uniqueWordCount < 4 || utf8Len < 20) &&
      _HIGH_RISK_SUBSTRINGS.some((sub) => lowered.includes(sub)))
  ) {
    score -= 35;
    guidance.push("Avoid common words, keyboard layouts, or predictable terms.");
  }

  // 6. Year pattern
  if (utf8Len < 20 && _YEAR_RE.test(passphrase)) {
    score -= 10;
    guidance.push("Avoid predictable years or dates.");
  }

  // 7. Repeated characters
  if (_hasRepeatedChar(chars)) {
    score -= 15;
    guidance.push("Avoid repeated characters or chunks.");
  }

  // 8. Repeated chunks
  if (_hasRepeatedChunk(chars)) {
    score -= 15;
    guidance.push("Avoid repeated characters or chunks.");
  }

  // 9. Sequential ASCII or keyboard run
  if (_hasAsciiOrKeyboardRun(lowered)) {
    score -= 15;
    guidance.push("Avoid sequential letters, digits, or keyboard runs.");
  }

  const clamped = Math.max(0, Math.min(100, score));
  let tier: PassphraseTier;
  if (clamped < 35) {
    tier = "deficient";
  } else if (clamped < WEAK_SCORE_THRESHOLD) {
    tier = "marginal";
  } else if (clamped < 80) {
    tier = "acceptable";
  } else {
    tier = "resolute";
  }

  const isWeak = clamped < WEAK_SCORE_THRESHOLD;
  if (isWeak && guidance.length === 0) {
    guidance.push("Add a fourth distinct word or mix character classes.");
  }
  return {
    tier,
    label: _TIER_LABELS[tier],
    isWeak,
    guidance: isWeak ? _dedupeCap(guidance) : [],
  };
}

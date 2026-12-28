"""Zero-dependency offline passphrase strength estimator for Sebald 2.0 (V.F.D.).

Guarantees:
- Pure, deterministic integer arithmetic matching ``web/src/core/passphrase.ts``
  and ``src/sebald_web/static/app.js`` identically across Unicode code points.
- Never echoes the input passphrase or exposes the internal numeric score in
  the returned ``PassphraseAssessment``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

WEAK_SCORE_THRESHOLD: int = 55

_WORD_SPLIT_RE = re.compile(r"[\s\-_./:,;]+")
_YEAR_RE = re.compile(r"(?:19|20)\d{2}")

_COMMON_EXACT_SET: frozenset[str] = frozenset(
    {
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
    }
)

_HIGH_RISK_SUBSTRINGS: tuple[str, ...] = (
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
)

_KEYBOARD_ROWS: tuple[str, ...] = (
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
    "1234567890",
)

_TIER_LABELS: dict[str, str] = {
    "empty": "No Passphrase Recorded",
    "deficient": "Insufficient Seal",
    "marginal": "Marginal Seal",
    "acceptable": "Standard Seal",
    "resolute": "Archive-Grade Seal",
}


@dataclass(frozen=True, slots=True)
class PassphraseAssessment:
    """Non-echoing passphrase assessment (no raw input or numeric score)."""

    tier: str
    label: str
    is_weak: bool
    guidance: tuple[str, ...]


def _is_ascii_lower(ch: str) -> bool:
    return "a" <= ch <= "z"


def _is_ascii_upper(ch: str) -> bool:
    return "A" <= ch <= "Z"


def _is_ascii_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def _has_repeated_char(chars: list[str]) -> bool:
    for i in range(len(chars) - 2):
        if chars[i] == chars[i + 1] == chars[i + 2]:
            return True
    return False


def _has_repeated_chunk(chars: list[str]) -> bool:
    n = len(chars)
    for k in range(2, 7):
        if n < k * 2:
            break
        # Adjacent duplicate chunk
        for i in range(n - 2 * k + 1):
            if chars[i : i + k] == chars[i + k : i + 2 * k]:
                return True
        # Non-overlapping chunk appearing >= 3 times
        if n >= k * 3:
            for i in range(n - k + 1):
                chunk = chars[i : i + k]
                count = 1
                j = i + k
                while j <= n - k:
                    if chars[j : j + k] == chunk:
                        count += 1
                        if count >= 3:
                            return True
                        j += k
                    else:
                        j += 1
    return False


def _has_ascii_or_keyboard_run(lowered: str) -> bool:
    lchars = list(lowered)
    n = len(lchars)
    if n < 4:
        return False
    # Check sequential ASCII runs (all +1 or all -1) across alphanumeric chars
    for i in range(n - 3):
        c0, c1, c2, c3 = lchars[i], lchars[i + 1], lchars[i + 2], lchars[i + 3]
        if all((_is_ascii_lower(c) or _is_ascii_digit(c)) for c in (c0, c1, c2, c3)):
            o0, o1, o2, o3 = ord(c0), ord(c1), ord(c2), ord(c3)
            if (o1 - o0 == 1 and o2 - o1 == 1 and o3 - o2 == 1) or (
                o0 - o1 == 1 and o1 - o2 == 1 and o2 - o3 == 1
            ):
                return True
    # Check keyboard row runs of length 4 (forward or reversed)
    for row in _KEYBOARD_ROWS:
        rev = row[::-1]
        for target in (row, rev):
            for i in range(len(target) - 3):
                if target[i : i + 4] in lowered:
                    return True
    return False


def _dedupe_cap(items: list[str], limit: int = 3) -> tuple[str, ...]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
            if len(out) >= limit:
                break
    return tuple(out)


def estimate_passphrase_strength(passphrase: str) -> PassphraseAssessment:
    """Assess passphrase strength offline without echoing input or scores."""
    if not isinstance(passphrase, str) or passphrase.strip() == "":
        return PassphraseAssessment(
            tier="empty",
            label=_TIER_LABELS["empty"],
            is_weak=True,
            guidance=("Provide a non-empty passphrase.",),
        )

    utf8_len = len(passphrase.encode("utf-8"))
    chars = list(passphrase)
    char_len = len(chars)
    lowered = passphrase.lower()

    score = 0
    guidance: list[str] = []

    # 1. UTF-8 byte length component
    if utf8_len < 8:
        guidance.append("Use at least 16 characters or 4+ distinct words.")
    elif utf8_len < 12:
        score += 8
        guidance.append("Extend length to 16+ characters or 4+ distinct words.")
    elif utf8_len < 16:
        score += 16
    elif utf8_len < 24:
        score += 28
    elif utf8_len < 32:
        score += 38
    else:
        score += 46

    # 2. Diceware-style unique words (code-point length >= 3)
    unique_words: list[str] = []
    seen_words: set[str] = set()
    for token in _WORD_SPLIT_RE.split(lowered):
        if len(token) >= 3 and token not in seen_words:
            seen_words.add(token)
            unique_words.append(token)
    unique_word_count = len(unique_words)
    total_word_chars = sum(len(w) for w in unique_words)

    if unique_word_count >= 4:
        score += 28 if total_word_chars >= 4 * unique_word_count else 20
    elif unique_word_count == 3 and utf8_len < 24:
        guidance.append("Add a fourth distinct word to strengthen the passphrase.")

    # 3. Character-class diversity (4 classes; whitespace excluded from symbols)
    has_lower = False
    has_upper = False
    has_digit = False
    has_other = False
    for ch in chars:
        if _is_ascii_lower(ch):
            has_lower = True
        elif _is_ascii_upper(ch):
            has_upper = True
        elif _is_ascii_digit(ch):
            has_digit = True
        elif not ch.isspace():
            has_other = True
    classes = int(has_lower) + int(has_upper) + int(has_digit) + int(has_other)
    if classes == 2:
        score += 8
    elif classes == 3:
        score += 16
    elif classes >= 4:
        score += 24

    # 4. Distinct character ratio (code-point based, integer arithmetic)
    unique_chars = len(set(chars))
    ratio_pct = (unique_chars * 100) // max(1, char_len)
    if ratio_pct >= 70:
        score += 6
    elif ratio_pct < 40 and char_len >= 6:
        score -= 15
        guidance.append("Avoid repeating the same characters or patterns.")

    # 5. Scoped common-string penalty
    alpha_only = "".join(c for c in lowered if _is_ascii_lower(c))
    alnum_only = "".join(c for c in lowered if _is_ascii_lower(c) or _is_ascii_digit(c))
    if (
        alpha_only in _COMMON_EXACT_SET
        or alnum_only in _COMMON_EXACT_SET
        or (
            (unique_word_count < 4 or utf8_len < 20)
            and any(sub in lowered for sub in _HIGH_RISK_SUBSTRINGS)
        )
    ):
        score -= 35
        guidance.append("Avoid common words, keyboard layouts, or predictable terms.")

    # 6. Year pattern
    if utf8_len < 20 and _YEAR_RE.search(passphrase) is not None:
        score -= 10
        guidance.append("Avoid predictable years or dates.")

    # 7. Repeated characters
    if _has_repeated_char(chars):
        score -= 15
        guidance.append("Avoid repeated characters or chunks.")

    # 8. Repeated chunks
    if _has_repeated_chunk(chars):
        score -= 15
        guidance.append("Avoid repeated characters or chunks.")

    # 9. Sequential ASCII or keyboard run
    if _has_ascii_or_keyboard_run(lowered):
        score -= 15
        guidance.append("Avoid sequential letters, digits, or keyboard runs.")

    clamped = max(0, min(100, score))
    if clamped < 35:
        tier = "deficient"
    elif clamped < WEAK_SCORE_THRESHOLD:
        tier = "marginal"
    elif clamped < 80:
        tier = "acceptable"
    else:
        tier = "resolute"

    is_weak = clamped < WEAK_SCORE_THRESHOLD
    if is_weak and not guidance:
        guidance.append("Add a fourth distinct word or mix character classes.")
    return PassphraseAssessment(
        tier=tier,
        label=_TIER_LABELS[tier],
        is_weak=is_weak,
        guidance=_dedupe_cap(guidance) if is_weak else (),
    )

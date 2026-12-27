"""Versioned, integrity-verified 2,048-word ASCII lexicon and permutation."""

from __future__ import annotations

import functools
import hashlib
import hmac
import re
import struct
from importlib import resources

from sebald_core.crypto import hmac_sha256
from sebald_core.errors import ConfigError

LEXICON_SIZE: int = 2048
LEXICON_VERSION: str = "v1"
LEXICON_FILENAME: str = "lexicon_v1.txt"
LEXICON_V1_SHA256: str = "a629cb8fbafed3b0177c7c77b01d203f767d902c28c4b11c87c52cd3de20b74a"

LEXICON_V2_VERSION: str = "v2"
LEXICON_V2_FILENAME: str = "lexicon_v2_nouns.txt"
LEXICON_V2_SHA256: str = "f0f19632da2bb06e0ae4ac2911c36af500f4b7f08b77cf2e679faac43e88d73f"

_WORD_RE = re.compile(r"^[a-z]+$")


def compute_lexicon_sha256(words: tuple[str, ...] | list[str]) -> str:
    """Compute canonical SHA-256 hex digest over LF-joined ASCII lexicon words."""
    return hashlib.sha256("\n".join(words).encode("ascii")).hexdigest()


def verify_lexicon_words(words: tuple[str, ...], expected_sha256: str = LEXICON_V1_SHA256) -> None:
    """Verify word count, ASCII regex, uniqueness, sorted order, and SHA-256 digest."""
    if len(words) != LEXICON_SIZE:
        raise ConfigError(f"Lexicon must contain exactly {LEXICON_SIZE} words; got {len(words)}.")
    if len(set(words)) != LEXICON_SIZE:
        raise ConfigError("Lexicon contains duplicate entries.")
    if list(words) != sorted(words):
        raise ConfigError("Lexicon must be sorted in ascending ASCII order.")
    for word in words:
        if not _WORD_RE.fullmatch(word):
            raise ConfigError("Lexicon contains an invalid non-lowercase-ASCII token.")

    digest = compute_lexicon_sha256(words)
    if not hmac.compare_digest(digest, expected_sha256):
        raise ConfigError("Lexicon SHA-256 checksum mismatch.")


@functools.lru_cache(maxsize=1)
def load_lexicon() -> tuple[str, ...]:
    """Load and verify the bundled 2,048-word canonical lexicon."""
    data_ref = resources.files("sebald_core.data").joinpath(LEXICON_FILENAME)
    try:
        raw_text = data_ref.read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError("Unable to read bundled lexicon.") from exc

    words = tuple(line.strip() for line in raw_text.splitlines() if line.strip() != "")
    verify_lexicon_words(words)
    return words


@functools.lru_cache(maxsize=1)
def canonical_index_map() -> dict[str, int]:
    """Return cached ``{word: index}`` lookup map for the canonical lexicon."""
    return {word: idx for idx, word in enumerate(load_lexicon())}


@functools.lru_cache(maxsize=1)
def load_lexicon_v2() -> tuple[str, ...]:
    """Load and verify the bundled 2,048-word singular-noun lexicon (v2)."""
    data_ref = resources.files("sebald_core.data").joinpath(LEXICON_V2_FILENAME)
    try:
        raw_text = data_ref.read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError("Unable to read bundled lexicon v2.") from exc

    words = tuple(line.strip() for line in raw_text.splitlines() if line.strip() != "")
    verify_lexicon_words(words, expected_sha256=LEXICON_V2_SHA256)
    return words


@functools.lru_cache(maxsize=1)
def canonical_index_map_v2() -> dict[str, int]:
    """Return cached ``{word: index}`` lookup map for the v2 singular-noun lexicon."""
    return {word: idx for idx, word in enumerate(load_lexicon_v2())}


class _HmacByteStream:
    """Deterministic byte stream backed by ``HMAC-SHA256(key, uint32_be(counter))``."""

    def __init__(self, key: bytes) -> None:
        self._key = key
        self._counter = 0
        self._buf = bytearray()

    def _refill(self) -> None:
        block = hmac_sha256(self._key, struct.pack(">I", self._counter))
        self._counter += 1
        self._buf.extend(block)

    def read_uint16_be(self) -> int:
        while len(self._buf) < 2:
            self._refill()
        value = (self._buf[0] << 8) | self._buf[1]
        del self._buf[:2]
        return value

    def randbelow(self, bound: int) -> int:
        """Uniformly sample ``[0, bound)`` via rejection sampling (zero modulo bias)."""
        if bound <= 1:
            return 0
        limit = (65536 // bound) * bound
        while True:
            sample = self.read_uint16_be()
            if sample < limit:
                return sample % bound


def permute_lexicon(
    lex_perm_key: bytes,
    words: tuple[str, ...] | None = None,
) -> tuple[tuple[str, ...], dict[str, int]]:
    """Deterministically Fisher-Yates shuffle the 2,048-word lexicon.

    Returns ``(permuted_words, inverse_index_map)``.
    """
    base = load_lexicon() if words is None else words
    items = list(base)
    stream = _HmacByteStream(lex_perm_key)

    for i in range(len(items) - 1, 0, -1):
        j = stream.randbelow(i + 1)
        items[i], items[j] = items[j], items[i]

    permuted = tuple(items)
    inverse = {word: idx for idx, word in enumerate(permuted)}
    return permuted, inverse

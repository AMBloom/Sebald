"""Public carrier filler vocabularies and offline closed-class POS tables.

All data is derived strictly from the repository's public carrier source pools
and compact stdlib-only closed-class word sets (zero network or NLP downloads).
"""

from __future__ import annotations

import functools
from collections.abc import Sequence

from sebald_carriers import correspondence, culinary, field_log, manifest, playbill
from sebald_core import filler
from sebald_core.crypto import (
    CARRIER_CORRESPONDENCE,
    CARRIER_CULINARY,
    CARRIER_FIELD_LOG,
    CARRIER_MANIFEST,
    CARRIER_NEUTRAL_PROSE,
    CARRIER_PLAYBILL,
)

BENCHMARK_CARRIER_IDS: tuple[int, ...] = (
    CARRIER_NEUTRAL_PROSE,
    CARRIER_CORRESPONDENCE,
    CARRIER_FIELD_LOG,
    CARRIER_PLAYBILL,
    CARRIER_CULINARY,
    CARRIER_MANIFEST,
)

_CARRIER_SOURCES: dict[
    int,
    tuple[str, Sequence[tuple[str, ...]], Sequence[tuple[str, ...]]],
] = {
    CARRIER_NEUTRAL_PROSE: ("neutral", filler._OPENING_SEEDS, filler._ARCHIVAL_CLAUSES),
    CARRIER_CORRESPONDENCE: ("correspondence", correspondence._OPENING_SEEDS, correspondence._CLAUSES),
    CARRIER_FIELD_LOG: ("field-log", field_log._OPENING_SEEDS, field_log._CLAUSES),
    CARRIER_PLAYBILL: ("playbill", playbill._OPENING_SEEDS, playbill._CLAUSES),
    CARRIER_CULINARY: ("culinary", culinary._OPENING_SEEDS, culinary._CLAUSES),
    CARRIER_MANIFEST: ("manifest", manifest._OPENING_SEEDS, manifest._CLAUSES),
}

# ---------------------------------------------------------------------------
# Compact closed-class POS sets (offline, zero external deps)
# ---------------------------------------------------------------------------

DETERMINERS: frozenset[str] = frozenset({
    "a", "an", "the", "this", "that", "these", "those", "each", "every",
    "one", "our", "their", "your", "my", "his", "her", "its", "no", "some",
    "any", "all", "both", "several", "two", "three", "four", "five", "six",
    "seven", "eight", "nine", "ten", "twelve",
})

# Determiners specifically expected to precede a singular/plural noun or NP.
NOUN_LEAD_DETERMINERS: frozenset[str] = frozenset({
    "the", "this", "that", "each", "every", "one", "our", "their", "your",
    "my", "his", "her", "its", "no", "a", "an",
})

PREPOSITIONS: frozenset[str] = frozenset({
    "in", "on", "at", "by", "for", "from", "with", "within", "into", "onto",
    "upon", "under", "over", "above", "below", "beneath", "beside", "behind",
    "beyond", "near", "against", "across", "along", "among", "around",
    "through", "throughout", "toward", "towards", "before", "after", "during",
    "until", "without", "except", "of", "between", "inside", "outside",
    "concerning", "regarding", "prior", "beneath", "amid", "past",
})

CONJUNCTIONS: frozenset[str] = frozenset({
    "and", "or", "but", "yet", "nor", "while", "whereas", "when", "whenever",
    "although", "though", "unless", "lest", "since", "because", "whether",
    "if", "so", "once", "than", "then",
})

AUX_MODALS: frozenset[str] = frozenset({
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had",
    "do", "does", "did", "will", "would", "should", "could", "must", "may",
    "might", "can", "shall",
})

PRONOUNS: frozenset[str] = frozenset({
    "it", "them", "they", "we", "he", "she", "there", "who", "which", "whom",
    "whose", "him", "us", "me", "you", "itself", "themselves", "ourselves",
})

FUNCTION_WORDS: frozenset[str] = (
    DETERMINERS | PREPOSITIONS | CONJUNCTIONS | AUX_MODALS | PRONOUNS
)

# Common non-noun suffix heuristics for rule-based offline F2 tagging.
_ADVERB_SUFFIXES: tuple[str, ...] = ("ly",)
_NON_NOUN_VERB_ADJ_SUFFIXES: tuple[str, ...] = (
    "ize", "ise", "ify", "ate", "ish", "ous", "ful", "less", "able", "ible",
    "ive", "al",
)
_VERB_INFLECTION_SUFFIXES: tuple[str, ...] = ("ed", "ing")

_NOUN_LIKE_EXCEPTIONS: frozenset[str] = frozenset({
    "awning", "bearing", "building", "ceiling", "clearing", "coupling",
    "crossing", "duckling", "dwelling", "engraving", "etching", "evening",
    "fledgling", "foundling", "gosling", "grating", "herring", "king",
    "landing", "lighting", "lining", "lodging", "meeting", "mooring",
    "molding", "morning", "opening", "painting", "pudding", "railing",
    "reading", "recording", "rigging", "ring", "sapling", "seedling",
    "shilling", "sling", "spring", "starling", "sting", "stocking", "string",
    "swing", "warning", "wedding", "wing", "yearling",
    "bed", "shed", "sled", "reed", "seed", "deed", "feed", "weed",
    "archive", "olive", "motive", "native", "relative", "directive",
    "journal", "manual", "signal", "medal", "metal", "pedal", "petal",
    "canal", "crystal", "mammal", "mineral", "numeral", "oval", "portal",
    "protest", "recital", "rehearsal", "rival", "sandal", "seneschal",
    "shawl", "terminal", "tribunal", "vassal", "vessel", "vial", "wall",
    "gate", "date", "crate", "plate", "slate", "rate", "mate", "state",
    "estate", "climate", "curate", "frigate", "magnet", "maggot", "palate",
    "pirate", "primate", "senate", "syndicate", "template", "tributary",
    "dish", "fish", "wish", "brush", "bush", "marsh", "parish", "radish",
    "rubbish", "varnish", "garment", "ornament", "document", "monument",
})

_NON_NOUN_FUNCTION_OR_ADVERB: frozenset[str] = FUNCTION_WORDS | frozenset({
    "very", "quite", "rather", "often", "always", "never", "still", "just",
    "almost", "only", "already", "also", "too", "here", "well", "not",
    "slowly", "gently", "softly", "quietly", "neatly", "briefly", "cleanly",
    "thinly", "promptly", "carefully", "deliberately", "heavily", "unusually",
    "noticeably", "precisely", "slightly", "twice", "thrice", "again", "away",
    "down", "up", "out", "off", "back", "now", "soon", "ever", "more", "most",
    "less", "least", "much", "many", "such", "other", "another", "same",
    "own", "even", "however", "therefore", "moreover", "otherwise", "instead",
    "meanwhile", "perhaps", "maybe", "simply", "merely", "entirely", "fully",
})


def carrier_slug(carrier_id: int) -> str:
    """Return canonical slug for a benchmarked carrier ID (0x00..0x05)."""
    return _CARRIER_SOURCES[carrier_id][0]


@functools.lru_cache(maxsize=None)
def build_carrier_openings(carrier_id: int) -> tuple[tuple[str, ...], ...]:
    """Return lowercased opening seeds for ``carrier_id``."""
    _, openings, _ = _CARRIER_SOURCES[carrier_id]
    return tuple(tuple(w.lower() for w in seed) for seed in openings)


@functools.lru_cache(maxsize=None)
def build_carrier_clauses(carrier_id: int) -> tuple[tuple[str, ...], ...]:
    """Return lowercased filler clauses for ``carrier_id``."""
    _, _, clauses = _CARRIER_SOURCES[carrier_id]
    return tuple(tuple(w.lower() for w in clause) for clause in clauses)


@functools.lru_cache(maxsize=None)
def build_carrier_vocab(carrier_id: int) -> frozenset[str]:
    """Return the complete public filler token vocabulary for ``carrier_id``."""
    vocab: set[str] = set()
    for group in (build_carrier_openings(carrier_id), build_carrier_clauses(carrier_id)):
        for clause in group:
            vocab.update(clause)
    return frozenset(vocab)


@functools.lru_cache(maxsize=None)
def build_clause_ending_bigrams(carrier_id: int) -> frozenset[tuple[str, str]]:
    """Return all genuine clause-ending bigrams from ``carrier_id`` source pools."""
    endings: set[tuple[str, str]] = set()
    for clause in build_carrier_clauses(carrier_id):
        if len(clause) >= 2:
            endings.add((clause[-2], clause[-1]))
    return frozenset(endings)


@functools.lru_cache(maxsize=None)
def build_carrier_role_map(carrier_id: int) -> dict[str, str]:
    """Infer coarse closed-class vs. content role for each carrier filler token."""
    roles: dict[str, str] = {}
    for word in build_carrier_vocab(carrier_id):
        if word in DETERMINERS:
            roles[word] = "DET"
        elif word in PREPOSITIONS:
            roles[word] = "PREP"
        elif word in CONJUNCTIONS:
            roles[word] = "CONJ"
        elif word in AUX_MODALS:
            roles[word] = "AUX"
        elif word in PRONOUNS:
            roles[word] = "PRON"
        elif word in _NON_NOUN_FUNCTION_OR_ADVERB or word.endswith("ly"):
            roles[word] = "ADV"
        else:
            roles[word] = "CONTENT"
    return roles


def looks_non_noun_after_determiner(word: str) -> bool:
    """Lightweight offline check whether ``word`` strongly violates a noun slot.

    Flags closed-class function words, ``-ly`` adverbs, and clear verb/adjective
    morphology (excluding reviewed concrete noun exceptions).
    """
    if word in _NON_NOUN_FUNCTION_OR_ADVERB:
        return True
    if word in _NOUN_LIKE_EXCEPTIONS:
        return False
    if len(word) >= 4 and word.endswith(_ADVERB_SUFFIXES):
        return True
    if len(word) >= 5 and word.endswith(_VERB_INFLECTION_SUFFIXES):
        return True
    if len(word) >= 6 and word.endswith(_NON_NOUN_VERB_ADJ_SUFFIXES):
        return True
    return False

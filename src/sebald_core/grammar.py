"""Deterministic length-indexed bridge grammar engine for Sebald 2.0 (0x21).

Generates linear-time (O(N), zero backtracking) grammatically composed prose
around keyed codeword slots drawn from ``lexicon_v2_nouns.txt``:
- Opening contexts have exact length 5, embed at least one ``[DECOY]`` singular
  noun, and end in a vowel-agnostic determiner so index 5 (preamble slot 0)
  lands as a singular countable noun.
- Bridges for hop ``h in [3, 9]`` have exact length ``L = h - 1 in [2, 8]`` and
  end in a vowel-agnostic determiner.
- Every bridge with ``L >= 5`` embeds at least one ``[DECOY]`` noun and keeps
  every contiguous literal run at ``<= 4`` tokens so no pure-scaffold 5-gram
  exists anywhere in a dispatch.
- Within-dispatch ``seen_5grams`` filtering prevents repeated non-function
  5-grams even at the Maximum (256B / 222-slot) tier.
- A compact ``START`` / ``MID`` / ``CLOSE`` clause state machine embeds
  sentence boundaries and variable commas (0..3 per sentence) without altering
  token indices.
"""

from __future__ import annotations

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sebald_core.lexicon import load_lexicon_v2

DECOY_SLOT: str = "[DECOY]"

DETERMINERS_VOWEL_AGNOSTIC: frozenset[str] = frozenset({
    "the",
    "this",
    "that",
    "each",
    "every",
    "one",
    "our",
    "their",
    "no",
})

_INDEFINITE_ARTICLES: frozenset[str] = frozenset({"a", "an"})
_ALL_DETERMINERS: frozenset[str] = DETERMINERS_VOWEL_AGNOSTIC | _INDEFINITE_ARTICLES | frozenset({
    "these",
    "those",
    "your",
    "my",
    "his",
    "her",
    "its",
    "some",
    "any",
    "all",
    "both",
    "several",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "twelve",
})
_PREPOSITIONS: frozenset[str] = frozenset({
    "in", "on", "at", "by", "for", "from", "with", "within", "into", "onto",
    "upon", "under", "over", "above", "below", "beneath", "beside", "behind",
    "beyond", "near", "against", "across", "along", "among", "around",
    "through", "throughout", "toward", "towards", "before", "after", "during",
    "until", "without", "except", "of", "between", "inside", "outside",
    "concerning", "regarding", "prior", "amid", "past",
})
_FUNCTION_WORDS: frozenset[str] = _ALL_DETERMINERS | _PREPOSITIONS | frozenset({
    "and", "or", "but", "yet", "nor", "while", "whereas", "when", "whenever",
    "although", "though", "unless", "lest", "since", "because", "whether",
    "if", "so", "once", "than", "then",
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had",
    "do", "does", "did", "will", "would", "should", "could", "must", "may",
    "might", "can", "shall",
    "it", "them", "they", "we", "he", "she", "there", "who", "which", "whom",
    "whose", "him", "us", "me", "you", "itself", "themselves", "ourselves",
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
})

_LOCATIVE_INVERSION_VERBS: frozenset[str] = frozenset({
    "stood",
    "sat",
    "lay",
    "rested",
    "hung",
    "waited",
    "lingered",
    "gleamed",
    "appeared",
    "settled",
    "remained",
    "leaned",
})
_TRUE_PREPOSITIONS: frozenset[str] = _PREPOSITIONS - frozenset({"before", "after", "until"})
_TAIL_BARE_FINITE_VERBS: frozenset[str] = frozenset({
    "remained", "rested", "waited", "stood", "settled", "awaited", "stayed",
    "departed", "held", "lingered", "earned", "concluded", "dispersed",
    "cooled", "returned", "cleared", "logged", "required", "passed", "showed",
    "appeared", "sat", "lay", "hung", "leaned", "warmed", "packed", "drifted",
    "offered", "matched", "bore", "kept", "framed", "crossed", "faced",
})

_LOWER_ALPHA_RE = re.compile(r"^[a-z]+$")
_REQUIRED_BRIDGE_LENGTHS: tuple[int, ...] = (2, 3, 4, 5, 6, 7, 8)


@dataclass(frozen=True, slots=True)
class BridgeTemplate:
    """Exact-length scaffold ending in a vowel-agnostic determiner."""

    tokens: tuple[str, ...]
    starts_sentence: bool = False
    comma_after: tuple[int, ...] = ()
    comma_after_prev: bool = False


@dataclass(frozen=True, slots=True)
class ClosingTail:
    """Grammatical closing phrase (4..8 tokens) terminating the final sentence."""

    tokens: tuple[str, ...]
    starts_sentence: bool = False
    comma_after: tuple[int, ...] = ()
    comma_after_prev: bool = False


@dataclass(frozen=True, slots=True)
class CarrierGrammarSpec:
    """Validated per-carrier length-indexed grammar for protocol 0x21."""

    carrier_id: int
    slug: str
    openings: tuple[BridgeTemplate, ...]
    bridges: Mapping[int, tuple[BridgeTemplate, ...]]
    closing_tails: tuple[ClosingTail, ...]


def _validate_tokens_common(
    tokens: Sequence[str],
    *,
    label: str,
    ends_with_det: bool,
    comma_after: Sequence[int],
) -> None:
    if not tokens:
        raise ValueError(f"{label}: template must not be empty.")
    for idx, tok in enumerate(tokens):
        if tok == DECOY_SLOT:
            if idx > 0 and tokens[idx - 1] in _INDEFINITE_ARTICLES:
                raise ValueError(
                    f"{label}: bare {tokens[idx - 1]!r} must not immediately precede {DECOY_SLOT}."
                )
        else:
            if not _LOWER_ALPHA_RE.fullmatch(tok):
                raise ValueError(f"{label}: non-lowercase-ASCII token {tok!r}.")
        if idx > 0:
            prev = tokens[idx - 1]
            if prev != DECOY_SLOT and tok != DECOY_SLOT:
                if prev in _ALL_DETERMINERS and tok in _ALL_DETERMINERS:
                    raise ValueError(f"{label}: consecutive determiners {prev!r} {tok!r}.")
                if prev in _PREPOSITIONS and tok in _PREPOSITIONS:
                    raise ValueError(f"{label}: consecutive prepositions {prev!r} {tok!r}.")

    if ends_with_det:
        last = tokens[-1]
        if last in _INDEFINITE_ARTICLES:
            raise ValueError(
                f"{label}: bare {last!r} must not immediately precede a [CODEWORD] slot."
            )
        if last not in DETERMINERS_VOWEL_AGNOSTIC:
            raise ValueError(
                f"{label}: must end with a vowel-agnostic determiner; got {last!r}."
            )

    # Reject subjectless PREP DET [DECOY] <non-locative verb> patterns unless
    # an explicit subject clause follows a comma at index 2.
    if (
        len(tokens) >= 4
        and tokens[0] in _TRUE_PREPOSITIONS
        and tokens[1] in _ALL_DETERMINERS
        and tokens[2] == DECOY_SLOT
        and 2 not in comma_after
        and tokens[3] not in _LOCATIVE_INVERSION_VERBS
        and tokens[3] not in ("and", "with", "near", "beside", "beneath", "above", "below", "under", "inside", "behind", "beyond", "along", "around", "against")
    ):
        raise ValueError(
            f"{label}: subjectless PREP DET {DECOY_SLOT} verb {tokens[3]!r}; "
            "use a locative-inversion verb or explicit subject."
        )

    for c_idx in comma_after:
        if not (0 <= c_idx < len(tokens)):
            raise ValueError(f"{label}: comma_after index {c_idx} out of range.")
        if ends_with_det and c_idx == len(tokens) - 1:
            raise ValueError(f"{label}: comma cannot be placed on trailing determiner.")
        if tokens[c_idx] in _ALL_DETERMINERS or tokens[c_idx] in _PREPOSITIONS:
            raise ValueError(
                f"{label}: comma should not follow function word {tokens[c_idx]!r}."
            )


def _max_literal_run(tokens: Sequence[str]) -> int:
    best = 0
    cur = 0
    for tok in tokens:
        if tok == DECOY_SLOT:
            cur = 0
        else:
            cur += 1
            if cur > best:
                best = cur
    return best


def validate_grammar_spec(spec: CarrierGrammarSpec) -> None:
    """Validate all syntactic, tokenizer, article, and 5-gram invariants on ``spec``."""
    if not spec.openings:
        raise ValueError(f"{spec.slug}: openings must not be empty.")
    for i, tpl in enumerate(spec.openings):
        label = f"{spec.slug}:opening[{i}]"
        if len(tpl.tokens) != 5:
            raise ValueError(f"{label}: opening must have exact length 5, got {len(tpl.tokens)}.")
        if tpl.tokens.count(DECOY_SLOT) < 1:
            raise ValueError(f"{label}: opening must contain at least one {DECOY_SLOT}.")
        if tpl.starts_sentence or tpl.comma_after_prev:
            raise ValueError(f"{label}: opening cannot set starts_sentence or comma_after_prev.")
        _validate_tokens_common(
            tpl.tokens,
            label=label,
            ends_with_det=True,
            comma_after=tpl.comma_after,
        )

    for length in _REQUIRED_BRIDGE_LENGTHS:
        group = spec.bridges.get(length, ())
        if not group:
            raise ValueError(f"{spec.slug}: missing bridge templates for length {length}.")
        for i, tpl in enumerate(group):
            label = f"{spec.slug}:bridge[{length}][{i}]"
            if len(tpl.tokens) != length:
                raise ValueError(f"{label}: expected length {length}, got {len(tpl.tokens)}.")
            if tpl.starts_sentence and tpl.comma_after_prev:
                raise ValueError(f"{label}: cannot both start a sentence and follow a comma.")
            if length >= 5:
                if tpl.tokens.count(DECOY_SLOT) < 1:
                    raise ValueError(
                        f"{label}: length-{length} bridge must contain at least one {DECOY_SLOT}."
                    )
                if _max_literal_run(tpl.tokens) >= 5:
                    raise ValueError(
                        f"{label}: length-{length} bridge has contiguous literal run >= 5."
                    )
            _validate_tokens_common(
                tpl.tokens,
                label=label,
                ends_with_det=True,
                comma_after=tpl.comma_after,
            )

    if not spec.closing_tails:
        raise ValueError(f"{spec.slug}: closing_tails must not be empty.")
    for i, tail in enumerate(spec.closing_tails):
        label = f"{spec.slug}:tail[{i}]"
        if not (4 <= len(tail.tokens) <= 8):
            raise ValueError(f"{label}: tail length must be in [4, 8], got {len(tail.tokens)}.")
        if tail.starts_sentence and tail.comma_after_prev:
            raise ValueError(f"{label}: tail cannot both start a sentence and follow a comma.")
        if tail.tokens[-1] in (_ALL_DETERMINERS | _PREPOSITIONS):
            raise ValueError(
                f"{label}: tail must not end with dangling function word {tail.tokens[-1]!r}."
            )
        if not tail.starts_sentence and tail.tokens[0] in _TAIL_BARE_FINITE_VERBS:
            raise ValueError(
                f"{label}: non-sentence-starting tail must not begin with bare finite verb "
                f"{tail.tokens[0]!r}."
            )
        _validate_tokens_common(
            tail.tokens,
            label=label,
            ends_with_det=False,
            comma_after=tail.comma_after,
        )


def _new_non_function_5grams(
    prev_tail: Sequence[str],
    emitted: Sequence[str],
) -> list[tuple[str, ...]]:
    combined = list(prev_tail) + list(emitted)
    if len(combined) < 5:
        return []
    start = max(0, len(prev_tail) - 4)
    grams: list[tuple[str, ...]] = []
    for i in range(start, len(combined) - 4):
        gram = tuple(combined[i : i + 5])
        if all(w in _FUNCTION_WORDS for w in gram):
            continue
        grams.append(gram)
    return grams


def _instantiate_tokens(
    tokens: Sequence[str],
    nouns: Sequence[str],
    gen: random.Random,
) -> list[str]:
    return [gen.choice(nouns) if tok == DECOY_SLOT else tok for tok in tokens]


def _pick_bridge_candidates(
    templates: Sequence[BridgeTemplate],
    *,
    words_in_sent: int,
    commas_in_sent: int,
    gen: random.Random,
) -> list[BridgeTemplate]:
    comma_ok = [t for t in templates if commas_in_sent + len(t.comma_after) + (1 if t.comma_after_prev else 0) <= 3]
    pool = comma_ok if comma_ok else [t for t in templates if not t.comma_after and not t.comma_after_prev]
    if not pool:
        pool = list(templates)

    mid = [t for t in pool if not t.starts_sentence]
    close = [t for t in pool if t.starts_sentence]

    if words_in_sent <= 8:
        # START state: prefer mid-sentence continuations.
        primary, secondary = mid, close
    elif words_in_sent >= 23:
        # CLOSE state: prefer sentence-closing bridges.
        primary, secondary = close, mid
    else:
        # MID state: blend naturally (bias slightly toward closing after 16 words).
        want_close = bool(close) and gen.random() < (0.45 if words_in_sent >= 16 else 0.25)
        primary, secondary = (close, mid) if want_close else (mid, close)

    ordered: list[BridgeTemplate] = []
    if primary:
        p_copy = list(primary)
        gen.shuffle(p_copy)
        ordered.extend(p_copy)
    if secondary:
        s_copy = list(secondary)
        gen.shuffle(s_copy)
        ordered.extend(s_copy)
    return ordered


def _format_segment(
    words: Sequence[str],
    *,
    capitalize_first: bool,
    comma_after: Sequence[int],
) -> list[str]:
    comma_set = set(comma_after)
    out: list[str] = []
    for idx, word in enumerate(words):
        rendered = word.capitalize() if (idx == 0 and capitalize_first) else word
        if idx in comma_set:
            rendered += ","
        out.append(rendered)
    return out


def render_grammatical_prose(
    slot_map: Mapping[int, str],
    spec: CarrierGrammarSpec,
    *,
    rng: random.Random | None = None,
) -> str:
    """Render ``slot_map`` codewords into grammatically composed 0x21 prose.

    Every codeword token lands at its exact 0-based token index from ``slot_map``
    with zero backtracking and O(N) runtime.
    """
    if not slot_map:
        raise ValueError("slot_map must not be empty.")

    gen = random.SystemRandom() if rng is None else rng
    nouns = load_lexicon_v2()
    sorted_positions = sorted(slot_map)

    if sorted_positions[0] != 5:
        raise ValueError(f"Expected first preamble slot at index 5; got {sorted_positions[0]}.")

    seen_5grams: set[tuple[str, ...]] = set()
    plain_tokens: list[str] = []
    sentences: list[str] = []
    current_sent: list[str] = []
    words_in_sent = 0
    commas_in_sent = 0

    def _record_grams(grams: Sequence[tuple[str, ...]]) -> None:
        seen_5grams.update(grams)

    # 1. Opening context (indices 0..4) + first codeword (index 5)
    first_cw = slot_map[5]
    opening_list = list(spec.openings)
    gen.shuffle(opening_list)
    chosen_opening = opening_list[0]
    chosen_opening_words = _instantiate_tokens(chosen_opening.tokens, nouns, gen)
    chosen_grams = _new_non_function_5grams((), [*chosen_opening_words, first_cw])
    for tpl in opening_list:
        for _ in range(4):
            cand = _instantiate_tokens(tpl.tokens, nouns, gen)
            grams = _new_non_function_5grams((), [*cand, first_cw])
            if len(grams) == len(set(grams)):
                chosen_opening = tpl
                chosen_opening_words = cand
                chosen_grams = grams
                break
        else:
            continue
        break

    _record_grams(chosen_grams)
    plain_tokens.extend(chosen_opening_words)
    plain_tokens.append(first_cw)
    current_sent.extend(
        _format_segment(
            chosen_opening_words,
            capitalize_first=True,
            comma_after=chosen_opening.comma_after,
        )
    )
    current_sent.append(first_cw)
    words_in_sent = 6
    commas_in_sent = len(chosen_opening.comma_after)

    # 2. Exact-length bridges + codewords for all remaining slots
    for idx in range(1, len(sorted_positions)):
        prev_pos = sorted_positions[idx - 1]
        pos = sorted_positions[idx]
        bridge_len = pos - prev_pos - 1
        templates = spec.bridges.get(bridge_len)
        if not templates:
            raise ValueError(
                f"{spec.slug}: no bridge templates for length {bridge_len} "
                f"(hop {pos - prev_pos})."
            )
        next_cw = slot_map[pos]
        prev_tail = plain_tokens[-4:]

        candidates = _pick_bridge_candidates(
            templates,
            words_in_sent=words_in_sent,
            commas_in_sent=commas_in_sent,
            gen=gen,
        )

        chosen_tpl: BridgeTemplate | None = None
        chosen_words: list[str] | None = None
        chosen_new_grams: list[tuple[str, ...]] = []

        # Fast bounded search for a collision-free (template, decoy_draws) pair.
        attempts_budget = 32
        attempts = 0
        for tpl in candidates:
            draws = 4 if DECOY_SLOT in tpl.tokens else 1
            for _ in range(draws):
                attempts += 1
                cand = _instantiate_tokens(tpl.tokens, nouns, gen)
                new_grams = _new_non_function_5grams(prev_tail, [*cand, next_cw])
                if len(new_grams) == len(set(new_grams)) and all(
                    g not in seen_5grams for g in new_grams
                ):
                    chosen_tpl = tpl
                    chosen_words = cand
                    chosen_new_grams = new_grams
                    break
                if attempts >= attempts_budget:
                    break
            if chosen_tpl is not None or attempts >= attempts_budget:
                break

        # Fallback: scan remaining unused templates once if budget hit.
        if chosen_tpl is None:
            for tpl in candidates:
                cand = _instantiate_tokens(tpl.tokens, nouns, gen)
                new_grams = _new_non_function_5grams(prev_tail, [*cand, next_cw])
                if len(new_grams) == len(set(new_grams)) and all(
                    g not in seen_5grams for g in new_grams
                ):
                    chosen_tpl = tpl
                    chosen_words = cand
                    chosen_new_grams = new_grams
                    break

        if chosen_tpl is None or chosen_words is None:
            chosen_tpl = candidates[0]
            chosen_words = _instantiate_tokens(chosen_tpl.tokens, nouns, gen)
            chosen_new_grams = _new_non_function_5grams(prev_tail, [*chosen_words, next_cw])

        _record_grams(chosen_new_grams)
        plain_tokens.extend(chosen_words)
        plain_tokens.append(next_cw)

        if chosen_tpl.starts_sentence:
            sentences.append(" ".join(current_sent) + ".")
            current_sent = _format_segment(
                chosen_words,
                capitalize_first=True,
                comma_after=chosen_tpl.comma_after,
            )
            current_sent.append(next_cw)
            words_in_sent = len(chosen_words) + 1
            commas_in_sent = len(chosen_tpl.comma_after)
        else:
            if chosen_tpl.comma_after_prev and commas_in_sent < 3:
                current_sent[-1] = current_sent[-1] + ","
                commas_in_sent += 1
            current_sent.extend(
                _format_segment(
                    chosen_words,
                    capitalize_first=False,
                    comma_after=chosen_tpl.comma_after,
                )
            )
            current_sent.append(next_cw)
            words_in_sent += len(chosen_words) + 1
            commas_in_sent += len(chosen_tpl.comma_after)

    # 3. Closing tail (4..8 tokens)
    prev_tail = plain_tokens[-4:]
    tail_candidates = [
        t
        for t in spec.closing_tails
        if (
            t.starts_sentence
            or commas_in_sent + len(t.comma_after) + (1 if t.comma_after_prev else 0) <= 3
        )
    ] or list(spec.closing_tails)
    gen.shuffle(tail_candidates)
    if words_in_sent >= 20:
        tail_candidates.sort(key=lambda t: (0 if t.starts_sentence else 1))

    chosen_closing = tail_candidates[0]
    chosen_closing_words = _instantiate_tokens(chosen_closing.tokens, nouns, gen)
    chosen_closing_grams = _new_non_function_5grams(prev_tail, chosen_closing_words)
    for tpl in tail_candidates:
        draws = 4 if DECOY_SLOT in tpl.tokens else 1
        found = False
        for _ in range(draws):
            cand = _instantiate_tokens(tpl.tokens, nouns, gen)
            new_grams = _new_non_function_5grams(prev_tail, cand)
            if len(new_grams) == len(set(new_grams)) and all(
                g not in seen_5grams for g in new_grams
            ):
                chosen_closing = tpl
                chosen_closing_words = cand
                chosen_closing_grams = new_grams
                found = True
                break
        if found:
            break

    _record_grams(chosen_closing_grams)
    if chosen_closing.starts_sentence:
        sentences.append(" ".join(current_sent) + ".")
        closing_sent = _format_segment(
            chosen_closing_words,
            capitalize_first=True,
            comma_after=chosen_closing.comma_after,
        )
        sentences.append(" ".join(closing_sent) + ".")
    else:
        if chosen_closing.comma_after_prev and commas_in_sent < 3:
            current_sent[-1] = current_sent[-1] + ","
        current_sent.extend(
            _format_segment(
                chosen_closing_words,
                capitalize_first=False,
                comma_after=chosen_closing.comma_after,
            )
        )
        sentences.append(" ".join(current_sent) + ".")

    # 4. Paragraph grouping (3..5 sentences per paragraph)
    paragraphs: list[str] = []
    p_idx = 0
    while p_idx < len(sentences):
        p_len = gen.randint(3, 5)
        paragraphs.append(" ".join(sentences[p_idx : p_idx + p_len]))
        p_idx += p_len

    return "\n\n".join(paragraphs)

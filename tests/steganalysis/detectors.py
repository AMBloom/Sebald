"""Pure, public-input steganalysis detectors for Sebald 2.0 (F1–F5 & F7).

Detectors inspect ONLY rendered dispatch text (plus public carrier source
vocabularies). Ground-truth slot indices are accepted strictly by evaluation
scoring helpers and never used to flag tokens.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence

from sebald_core.lexicon import load_lexicon, load_lexicon_v2
from sebald_core.tokenize import extract_dispatch_body, tokenize
from tests.steganalysis import (
    CollisionAudit,
    F1Score,
    F2Metrics,
    F3Metrics,
    F4Metrics,
    F5Metrics,
)
from tests.steganalysis.vocab import (
    DETERMINERS,
    FUNCTION_WORDS,
    NOUN_LEAD_DETERMINERS,
    PREPOSITIONS,
    build_carrier_vocab,
    build_carrier_vocab_v2,
    build_clause_ending_bigrams,
    carrier_slug,
    is_v2_clause_boundary,
    looks_non_noun_after_determiner,
)


def _resolve_vocab(
    carrier_id: int,
    *,
    version: str = "0x20",
    include_decoy_lexicon: bool = True,
) -> frozenset[str]:
    if version == "0x21":
        return build_carrier_vocab_v2(
            carrier_id,
            include_decoy_lexicon=include_decoy_lexicon,
        )
    return build_carrier_vocab(carrier_id)


def _shannon_entropy_bits(counts: Sequence[int]) -> float:
    total = sum(counts)
    if total <= 0:
        return 0.0
    entropy = 0.0
    for c in counts:
        if c > 0:
            p = c / total
            entropy -= p * math.log2(p)
    return entropy


# ---------------------------------------------------------------------------
# F1 / F7 — Filler-Vocabulary Membership Detector & Collision Audit
# ---------------------------------------------------------------------------

def detect_f1_membership(
    dispatch_text: str,
    carrier_id: int,
    *,
    version: str = "0x20",
    include_decoy_lexicon: bool = True,
) -> frozenset[int]:
    """Flag 0-based body token indices absent from the carrier's filler vocabulary."""
    vocab = _resolve_vocab(
        carrier_id,
        version=version,
        include_decoy_lexicon=include_decoy_lexicon,
    )
    tokens = tokenize(extract_dispatch_body(dispatch_text))
    return frozenset(idx for idx, tok in enumerate(tokens) if tok not in vocab)


def score_f1(
    flagged_indices: frozenset[int],
    true_slot_indices: frozenset[int],
    total_tokens: int,
) -> F1Score:
    """Compute precision, recall, F1, and codeword base rate for F1 detection."""
    tp = len(flagged_indices & true_slot_indices)
    fp = len(flagged_indices - true_slot_indices)
    fn = len(true_slot_indices - flagged_indices)
    tn = max(0, total_tokens - tp - fp - fn)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    base_rate = len(true_slot_indices) / total_tokens if total_tokens > 0 else 0.0

    return F1Score(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=precision,
        recall=recall,
        f1=f1,
        codeword_base_rate=base_rate,
    )


def audit_collisions(carrier_id: int) -> CollisionAudit:
    """Report filler-vs-lexicon word overlap for both lexicon_v1 and lexicon_v2_nouns."""
    vocab = build_carrier_vocab(carrier_id)
    lex_v1 = set(load_lexicon())
    lex_v2 = set(load_lexicon_v2())

    ov1 = tuple(sorted(vocab & lex_v1))
    ov2 = tuple(sorted(vocab & lex_v2))

    return CollisionAudit(
        carrier_id=carrier_id,
        carrier_slug=carrier_slug(carrier_id),
        filler_vocab_size=len(vocab),
        lexicon_v1_overlap_count=len(ov1),
        lexicon_v1_overlap_fraction=len(ov1) / len(lex_v1),
        lexicon_v1_overlap_words=ov1,
        lexicon_v2_overlap_count=len(ov2),
        lexicon_v2_overlap_fraction=len(ov2) / len(lex_v2),
        lexicon_v2_overlap_words=ov2,
    )


# ---------------------------------------------------------------------------
# F2 — Offline Rule-Based Grammatical-Class Mismatch Detector
# ---------------------------------------------------------------------------

def detect_f2_grammatical_mismatch(
    dispatch_text: str,
    carrier_id: int,
    *,
    true_slot_positions: frozenset[int] | None = None,
    version: str = "0x20",
    include_decoy_lexicon: bool = True,
) -> F2Metrics:
    """Measure local syntactic-role violations without external NLP dependencies.

    Counts three deterministic violation classes:
    1. ``function_word_overwrite``: suspect out-of-vocab token immediately
       flanked by two content words where a closed-class word (PREP/CONJ/AUX/DET)
       is broken, or two out-of-context adjacent content-word collisions created
       by replacing a function token (e.g. ``NOUN [OOV] NOUN``).
    2. ``non_noun_in_noun_slot``: token immediately after a noun-leading
       determiner (``the``, ``this``, ``each``, ``one``, etc.) exhibiting clear
       non-noun morphology or closed-class membership.
    3. ``determiner_chain_or_orphan``: consecutive determiners/prepositions
       (e.g., ``the the``, ``in of``) or trailing dangling determiner/preposition
       at a sentence boundary.
    """
    body = extract_dispatch_body(dispatch_text)
    tokens = tokenize(body)
    vocab = _resolve_vocab(
        carrier_id,
        version=version,
        include_decoy_lexicon=include_decoy_lexicon,
    )

    # Identify sentence-final token indices from raw body punctuation.
    sentence_ends: set[int] = set()
    raw_words = body.split()
    tok_cursor = 0
    for rw in raw_words:
        cleaned = tokenize(rw)
        if cleaned:
            tok_cursor += len(cleaned)
            if rw.rstrip().endswith((".", "!", "?")):
                sentence_ends.add(tok_cursor - 1)

    fw_overwrite = 0
    non_noun_in_slot = 0
    det_chain_or_orphan = 0
    codeword_violation_indices: set[int] = set()

    n = len(tokens)
    for i, tok in enumerate(tokens):
        prev_tok = tokens[i - 1] if i > 0 else None
        next_tok = tokens[i + 1] if i + 1 < n else None

        # 1. Non-noun immediately following a determiner
        if prev_tok in NOUN_LEAD_DETERMINERS and looks_non_noun_after_determiner(tok):
            non_noun_in_slot += 1
            if true_slot_positions is not None and i in true_slot_positions:
                codeword_violation_indices.add(i)

        # 2. Adjacent determiners/prepositions or dangling sentence-final function word
        if prev_tok is not None:
            if (prev_tok in DETERMINERS and tok in DETERMINERS) or (
                prev_tok in PREPOSITIONS and tok in PREPOSITIONS
            ):
                det_chain_or_orphan += 1
                if true_slot_positions is not None and i in true_slot_positions:
                    codeword_violation_indices.add(i)

        if i in sentence_ends and tok in (DETERMINERS | PREPOSITIONS):
            det_chain_or_orphan += 1
            if true_slot_positions is not None and i in true_slot_positions:
                codeword_violation_indices.add(i)

        # 3. Function-word overwrite signal (out-of-vocab token breaking a syntactic link)
        if tok not in vocab:
            # Isolated non-filler word right after/before closed-class words in an unexpected way,
            # or an out-of-vocab word with non-noun signature anywhere inside the prose stream.
            if (
                prev_tok in PREPOSITIONS and next_tok in PREPOSITIONS
            ) or (
                prev_tok in DETERMINERS and next_tok in DETERMINERS
            ) or (
                prev_tok in FUNCTION_WORDS and tok in FUNCTION_WORDS
            ) or (
                prev_tok not in FUNCTION_WORDS
                and next_tok not in FUNCTION_WORDS
                and prev_tok is not None
                and next_tok is not None
                and looks_non_noun_after_determiner(tok)
            ):
                fw_overwrite += 1
                if true_slot_positions is not None and i in true_slot_positions:
                    codeword_violation_indices.add(i)

    total_violations = fw_overwrite + non_noun_in_slot + det_chain_or_orphan
    violation_rate = total_violations / n if n > 0 else 0.0
    cw_rate: float | None = None
    if true_slot_positions is not None and len(true_slot_positions) > 0:
        cw_rate = len(codeword_violation_indices) / len(true_slot_positions)

    return F2Metrics(
        total_tokens=n,
        function_word_overwrite=fw_overwrite,
        non_noun_in_noun_slot=non_noun_in_slot,
        determiner_chain_or_orphan=det_chain_or_orphan,
        total_violations=total_violations,
        violation_rate=violation_rate,
        codeword_violation_rate=cw_rate,
    )


# ---------------------------------------------------------------------------
# F3 — Within-Dispatch 5-Gram Repetition Detector
# ---------------------------------------------------------------------------

def detect_f3_5gram_repetition(dispatch_text: str) -> F3Metrics:
    """Count repeated non-function-word 5-grams within one dispatch body."""
    tokens = tokenize(extract_dispatch_body(dispatch_text))
    if len(tokens) < 5:
        return F3Metrics(
            total_5grams=0,
            unique_5grams=0,
            repeated_distinct_5grams=0,
            max_repetition_count=0,
            mean_repetition_count=0.0,
            excess_repetition_ratio=0.0,
        )

    counts: Counter[tuple[str, ...]] = Counter()
    for i in range(len(tokens) - 4):
        gram = tuple(tokens[i : i + 5])
        if all(w in FUNCTION_WORDS for w in gram):
            continue
        counts[gram] += 1

    total = sum(counts.values())
    unique = len(counts)
    if unique == 0:
        return F3Metrics(
            total_5grams=0,
            unique_5grams=0,
            repeated_distinct_5grams=0,
            max_repetition_count=0,
            mean_repetition_count=0.0,
            excess_repetition_ratio=0.0,
        )

    repeated = sum(1 for c in counts.values() if c >= 2)
    max_rep = max(counts.values())
    mean_rep = total / unique
    excess_ratio = 1.0 - (unique / total)

    return F3Metrics(
        total_5grams=total,
        unique_5grams=unique,
        repeated_distinct_5grams=repeated,
        max_repetition_count=max_rep,
        mean_repetition_count=mean_rep,
        excess_repetition_ratio=excess_ratio,
    )


# ---------------------------------------------------------------------------
# F4 — Punctuation Offset & Cadence Detector
# ---------------------------------------------------------------------------

def detect_f4_punctuation_cadence(
    dispatch_text: str,
    carrier_id: int,
    *,
    version: str = "0x20",
) -> F4Metrics:
    """Measure sentence lengths, comma offsets (1-based token index), and clause boundaries."""
    body = extract_dispatch_body(dispatch_text)
    raw_sentences = [s.strip() for s in body.replace("\n", " ").split(".") if s.strip()]
    clause_endings = build_clause_ending_bigrams(carrier_id) if version == "0x20" else frozenset()

    sent_lengths: list[int] = []
    commas_per_sent: list[int] = []
    comma_offsets: Counter[int] = Counter()
    clause_boundary_hits = 0

    for sent in raw_sentences:
        raw_words = sent.split()
        if not raw_words:
            continue
        sent_tokens: list[str] = []
        sent_commas = 0
        for rw in raw_words:
            toks = tokenize(rw)
            if not toks:
                continue
            sent_tokens.extend(toks)
            if rw.endswith(","):
                # 1-based word count preceding the comma (matches comma_pos in base.py/filler.py).
                comma_offsets[len(sent_tokens)] += 1
                sent_commas += 1

        if not sent_tokens:
            continue
        sent_lengths.append(len(sent_tokens))
        commas_per_sent.append(sent_commas)
        if version == "0x21":
            if is_v2_clause_boundary(sent_tokens, carrier_id):
                clause_boundary_hits += 1
        elif len(sent_tokens) >= 2 and (sent_tokens[-2], sent_tokens[-1]) in clause_endings:
            clause_boundary_hits += 1

    if not sent_lengths:
        return F4Metrics(
            sentence_count=0,
            sentence_len_min=0,
            sentence_len_max=0,
            sentence_len_mean=0.0,
            sentence_len_std=0.0,
            commas_per_sentence_min=0,
            commas_per_sentence_max=0,
            commas_per_sentence_mean=0.0,
            commas_per_sentence_dist={},
            comma_offset_dist={},
            comma_offset_5_8_fraction=0.0,
            comma_offset_entropy_bits=0.0,
            period_at_clause_boundary_rate=0.0,
        )

    total_commas = sum(comma_offsets.values())
    in_5_8 = sum(count for off, count in comma_offsets.items() if 5 <= off <= 8)
    frac_5_8 = in_5_8 / total_commas if total_commas > 0 else 0.0

    cps_dist = Counter(commas_per_sent)
    std_len = statistics.pstdev(sent_lengths) if len(sent_lengths) > 1 else 0.0

    return F4Metrics(
        sentence_count=len(sent_lengths),
        sentence_len_min=min(sent_lengths),
        sentence_len_max=max(sent_lengths),
        sentence_len_mean=sum(sent_lengths) / len(sent_lengths),
        sentence_len_std=std_len,
        commas_per_sentence_min=min(commas_per_sent),
        commas_per_sentence_max=max(commas_per_sent),
        commas_per_sentence_mean=sum(commas_per_sent) / len(commas_per_sent),
        commas_per_sentence_dist={k: cps_dist[k] for k in sorted(cps_dist)},
        comma_offset_dist={k: comma_offsets[k] for k in sorted(comma_offsets)},
        comma_offset_5_8_fraction=frac_5_8,
        comma_offset_entropy_bits=_shannon_entropy_bits(list(comma_offsets.values())),
        period_at_clause_boundary_rate=clause_boundary_hits / len(sent_lengths),
    )


# ---------------------------------------------------------------------------
# F5 — Opening & Sixth-Token Exposure Detector
# ---------------------------------------------------------------------------

def detect_f5_opening_and_sixth_token(
    dispatch_texts: Iterable[str],
    carrier_id: int,
    *,
    version: str = "0x20",
    include_decoy_lexicon: bool = True,
) -> F5Metrics:
    """Measure opening 5-gram entropy and token-index-5 vocabulary exposure gap."""
    vocab = _resolve_vocab(
        carrier_id,
        version=version,
        include_decoy_lexicon=include_decoy_lexicon,
    )
    opening_counts: Counter[tuple[str, ...]] = Counter()
    tok5_in = 0
    surr_0_4_in = 0
    surr_0_4_total = 0
    surr_6_10_in = 0
    surr_6_10_total = 0
    sample_count = 0

    for text in dispatch_texts:
        tokens = tokenize(extract_dispatch_body(text))
        if len(tokens) < 11:
            continue
        sample_count += 1
        opening_counts[tuple(tokens[0:5])] += 1
        if tokens[5] in vocab:
            tok5_in += 1
        for i in range(0, 5):
            surr_0_4_total += 1
            if tokens[i] in vocab:
                surr_0_4_in += 1
        for i in range(6, 11):
            surr_6_10_total += 1
            if tokens[i] in vocab:
                surr_6_10_in += 1

    if sample_count == 0:
        return F5Metrics(
            sample_count=0,
            unique_opening_5grams=0,
            opening_entropy_bits=0.0,
            token_5_in_filler_vocab_rate=0.0,
            surrounding_0_4_in_filler_vocab_rate=0.0,
            surrounding_6_10_in_filler_vocab_rate=0.0,
            token_5_exposure_gap=0.0,
        )

    tok5_rate = tok5_in / sample_count
    s04_rate = surr_0_4_in / surr_0_4_total
    s610_rate = surr_6_10_in / surr_6_10_total
    surrounding_avg = (s04_rate + s610_rate) / 2.0

    return F5Metrics(
        sample_count=sample_count,
        unique_opening_5grams=len(opening_counts),
        opening_entropy_bits=_shannon_entropy_bits(list(opening_counts.values())),
        token_5_in_filler_vocab_rate=tok5_rate,
        surrounding_0_4_in_filler_vocab_rate=s04_rate,
        surrounding_6_10_in_filler_vocab_rate=s610_rate,
        token_5_exposure_gap=surrounding_avg - tok5_rate,
    )

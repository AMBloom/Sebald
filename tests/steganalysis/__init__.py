"""Public-input automated steganalysis harness for Sebald 2.0 (V.F.D.).

All detectors inspect only rendered dispatch text and public carrier filler
pools (zero passphrases, zero private keys). Ground-truth slot positions are
used solely for scoring precision/recall/F1 metrics.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class F1Score:
    """Precision/recall/F1 evaluation for F1 filler-vocabulary membership."""

    tp: int
    fp: int
    fn: int
    tn: int
    precision: float
    recall: float
    f1: float
    codeword_base_rate: float


@dataclass(frozen=True, slots=True)
class CollisionAudit:
    """F7 filler-vs-lexicon word overlap audit for one carrier."""

    carrier_id: int
    carrier_slug: str
    filler_vocab_size: int
    lexicon_v1_overlap_count: int
    lexicon_v1_overlap_fraction: float
    lexicon_v1_overlap_words: tuple[str, ...]
    lexicon_v2_overlap_count: int
    lexicon_v2_overlap_fraction: float
    lexicon_v2_overlap_words: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class F2Metrics:
    """Rule-based offline grammatical-class mismatch metrics for one dispatch."""

    total_tokens: int
    function_word_overwrite: int
    non_noun_in_noun_slot: int
    determiner_chain_or_orphan: int
    total_violations: int
    violation_rate: float
    codeword_violation_rate: float | None


@dataclass(frozen=True, slots=True)
class F3Metrics:
    """Within-dispatch non-function 5-gram repetition metrics."""

    total_5grams: int
    unique_5grams: int
    repeated_distinct_5grams: int
    max_repetition_count: int
    mean_repetition_count: float
    excess_repetition_ratio: float


@dataclass(frozen=True, slots=True)
class F4Metrics:
    """Punctuation offset and sentence cadence metrics."""

    sentence_count: int
    sentence_len_min: int
    sentence_len_max: int
    sentence_len_mean: float
    sentence_len_std: float
    commas_per_sentence_min: int
    commas_per_sentence_max: int
    commas_per_sentence_mean: float
    commas_per_sentence_dist: dict[int, int]
    comma_offset_dist: dict[int, int]
    comma_offset_5_8_fraction: float
    comma_offset_entropy_bits: float
    period_at_clause_boundary_rate: float


@dataclass(frozen=True, slots=True)
class F5Metrics:
    """Opening-seed diversity and sixth-token (index 5) exposure metrics."""

    sample_count: int
    unique_opening_5grams: int
    opening_entropy_bits: float
    token_5_in_filler_vocab_rate: float
    surrounding_0_4_in_filler_vocab_rate: float
    surrounding_6_10_in_filler_vocab_rate: float
    token_5_exposure_gap: float


@dataclass(frozen=True, slots=True)
class DispatchSample:
    """A sampled dispatch plus ground-truth slot positions for evaluation only."""

    carrier_id: int
    carrier_slug: str
    bucket_size: int
    dispatch_text: str
    preamble_positions: tuple[int, ...]
    payload_positions: tuple[int, ...]
    total_tokens: int

    @property
    def all_slot_positions(self) -> frozenset[int]:
        return frozenset(self.preamble_positions) | frozenset(self.payload_positions)


__all__ = [
    "CollisionAudit",
    "DispatchSample",
    "F1Score",
    "F2Metrics",
    "F3Metrics",
    "F4Metrics",
    "F5Metrics",
]

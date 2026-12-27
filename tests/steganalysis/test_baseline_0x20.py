"""Fast offline steganalysis baseline tests for protocol 0x20 (Sprint 7)."""

from __future__ import annotations

import json
from pathlib import Path

from sebald_core.crypto import BUCKET_SIZES
from sebald_core.lexicon import load_lexicon, load_lexicon_v2
from sebald_core.stego import decode_dispatch
from tests.steganalysis.detectors import (
    audit_collisions,
    detect_f1_membership,
    detect_f2_grammatical_mismatch,
    detect_f3_5gram_repetition,
    detect_f4_punctuation_cadence,
    detect_f5_opening_and_sixth_token,
    score_f1,
)
from tests.steganalysis.sampler import sample_v0x20_dispatch
from tests.steganalysis.vocab import BENCHMARK_CARRIER_IDS, build_carrier_vocab

FROZEN_VECTOR_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "frozen_v0x20_dispatch.json"
)
BASELINE_REPORT_PATH = (
    Path(__file__).resolve().parent / "baselines" / "v0x20_baseline.json"
)
BUCKETS: tuple[int, ...] = tuple(BUCKET_SIZES[i] for i in sorted(BUCKET_SIZES))


def test_frozen_v0x20_vector_decodes_and_reproduces_f1_baseline() -> None:
    """Real unmodified RFC 9106 Argon2id decode + F1 baseline regression lock."""
    vector = json.loads(FROZEN_VECTOR_PATH.read_text(encoding="utf-8"))

    decoded = decode_dispatch(vector["dispatch_text"], vector["passphrase"])
    assert decoded.plaintext == vector["expected_plaintext"]
    assert decoded.preamble.carrier_id == vector["carrier_id"] == 0x00
    assert decoded.bucket_size == vector["bucket_size"] == 64

    flagged = detect_f1_membership(vector["dispatch_text"], vector["carrier_id"])
    true_slots = frozenset(vector["preamble_positions"]) | frozenset(vector["payload_positions"])
    score = score_f1(flagged, true_slots, vector["total_tokens"])
    assert score.precision >= 0.99
    assert score.recall >= 0.98
    assert score.fp == 0


def test_f7_collision_audit_matches_live_source_pools() -> None:
    lex_v1 = set(load_lexicon())
    lex_v2 = set(load_lexicon_v2())
    baseline = json.loads(BASELINE_REPORT_PATH.read_text(encoding="utf-8"))

    for cid in BENCHMARK_CARRIER_IDS:
        audit = audit_collisions(cid)
        vocab = build_carrier_vocab(cid)
        assert audit.filler_vocab_size == len(vocab)
        assert audit.lexicon_v1_overlap_count == len(vocab & lex_v1)
        assert audit.lexicon_v2_overlap_count == len(vocab & lex_v2)
        assert list(audit.lexicon_v1_overlap_words) == sorted(vocab & lex_v1)
        assert list(audit.lexicon_v2_overlap_words) == sorted(vocab & lex_v2)

        recorded = baseline["f7_collision_audit"][f"0x{cid:02x}"]
        assert recorded["lexicon_v1_overlap_count"] == audit.lexicon_v1_overlap_count
        assert recorded["lexicon_v2_overlap_count"] == audit.lexicon_v2_overlap_count


def test_all_detectors_reproduce_0x20_baseline_across_carriers_and_tiers() -> None:
    """Fast 5-sample/cell sweep (120 dispatches) verifying all 5 detectors."""
    samples_per_cell = 5
    for cid in BENCHMARK_CARRIER_IDS:
        carrier_texts: list[str] = []
        tp = fp = fn = 0
        f2_total_violations = 0
        f4_58_fracs: list[float] = []

        for bucket in BUCKETS:
            f3_max_bucket = 0
            for idx in range(samples_per_cell):
                sample = sample_v0x20_dispatch(
                    cid,
                    bucket,
                    seed=900_000 + (cid * 10_000) + (bucket * 10) + idx,
                )
                true_slots = sample.all_slot_positions
                carrier_texts.append(sample.dispatch_text)

                flagged = detect_f1_membership(sample.dispatch_text, cid)
                f1 = score_f1(flagged, true_slots, sample.total_tokens)
                tp += f1.tp
                fp += f1.fp
                fn += f1.fn

                f2 = detect_f2_grammatical_mismatch(
                    sample.dispatch_text,
                    cid,
                    true_slot_positions=true_slots,
                )
                f2_total_violations += f2.total_violations

                f3 = detect_f3_5gram_repetition(sample.dispatch_text)
                if f3.max_repetition_count > f3_max_bucket:
                    f3_max_bucket = f3.max_repetition_count

                f4 = detect_f4_punctuation_cadence(sample.dispatch_text, cid)
                f4_58_fracs.append(f4.comma_offset_5_8_fraction)

            if bucket >= 128:
                assert f3_max_bucket >= 2, f"Expected 5-gram repetition on 0x{cid:02x} {bucket}B"

        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        assert precision == 1.0
        assert recall >= 0.98
        assert f2_total_violations > 0
        assert all(frac == 1.0 for frac in f4_58_fracs)

        f5 = detect_f5_opening_and_sixth_token(carrier_texts, cid)
        assert f5.sample_count == samples_per_cell * len(BUCKETS)
        assert f5.unique_opening_5grams <= 5
        assert f5.token_5_exposure_gap >= 0.85

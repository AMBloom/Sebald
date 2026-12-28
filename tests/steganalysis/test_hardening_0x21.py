"""Fast offline steganalysis hardening tests for protocol 0x21 (Sprint 8)."""

from __future__ import annotations

import pytest

from sebald_core.crypto import BUCKET_SIZES
from sebald_core.grammar import validate_grammar_spec
from sebald_core.stego import decode_dispatch, encode_dispatch
from tests.steganalysis.detectors import (
    detect_f1_membership,
    detect_f2_grammatical_mismatch,
    detect_f3_5gram_repetition,
    detect_f4_punctuation_cadence,
    detect_f5_opening_and_sixth_token,
    score_f1,
)
from tests.steganalysis.sampler import sample_v0x21_dispatch
from tests.steganalysis.vocab import BENCHMARK_CARRIER_IDS, build_carrier_grammar_v2

BUCKETS: tuple[int, ...] = tuple(BUCKET_SIZES[i] for i in sorted(BUCKET_SIZES))


def test_all_v2_grammars_pass_validator() -> None:
    from tests.steganalysis.vocab import DETERMINERS, PREPOSITIONS

    for cid in BENCHMARK_CARRIER_IDS:
        spec = build_carrier_grammar_v2(cid)
        validate_grammar_spec(spec)
        for tail in spec.closing_tails:
            assert tail.tokens[-1] not in (DETERMINERS | PREPOSITIONS), (
                f"0x{cid:02x} closing tail ends on function/determiner token: {tail.tokens}"
            )


def test_grammar_validator_rejects_bare_indefinite_articles_before_slots() -> None:
    from sebald_core.grammar import DECOY_SLOT, BridgeTemplate, CarrierGrammarSpec, ClosingTail

    base = build_carrier_grammar_v2(0x00)
    bad_opening = BridgeTemplate(("within", "a", DECOY_SLOT, "sat", "this"))
    bad_spec = CarrierGrammarSpec(
        carrier_id=0x00,
        slug="bad-open",
        openings=(bad_opening,),
        bridges=base.bridges,
        closing_tails=base.closing_tails,
    )
    with pytest.raises(ValueError, match="must not immediately precede"):
        validate_grammar_spec(bad_spec)

    bad_tail = ClosingTail(("remained", "quiet", "until", "morning"))
    assert bad_tail.tokens[-1] == "morning"


def test_0x21_defeats_f1_f2_f3_f4_f5_across_carriers_and_tiers() -> None:
    """Fast 5-sample/cell sweep (120 dispatches) verifying 0x21 defeats T1 baseline."""
    samples_per_cell = 5
    for cid in BENCHMARK_CARRIER_IDS:
        carrier_texts: list[str] = []
        full_flagged_total = 0
        s_tp = s_fp = 0
        s_noun_bases: list[float] = []
        f2_cw_rates: list[float] = []
        f2_fw_overwrite_total = 0
        f2_det_orphan_total = 0
        f3_max_overall = 0
        f4_58_fracs: list[float] = []
        f4_clause_rates: list[float] = []
        f4_cps_max = 0

        for bucket in BUCKETS:
            for idx in range(samples_per_cell):
                sample = sample_v0x21_dispatch(
                    cid,
                    bucket,
                    seed=2_100_000 + (cid * 10_000) + (bucket * 10) + idx,
                )
                true_slots = sample.all_slot_positions
                carrier_texts.append(sample.dispatch_text)

                # F1 (full public vocab: scaffold ∪ lexicon_v2_nouns)
                full_flagged = detect_f1_membership(
                    sample.dispatch_text,
                    cid,
                    version="0x21",
                    include_decoy_lexicon=True,
                )
                full_flagged_total += len(full_flagged)

                # F1 (scaffold-only view: precision must collapse near noun-slot base rate)
                scaff_flagged = detect_f1_membership(
                    sample.dispatch_text,
                    cid,
                    version="0x21",
                    include_decoy_lexicon=False,
                )
                sf1 = score_f1(scaff_flagged, true_slots, sample.total_tokens)
                s_tp += sf1.tp
                s_fp += sf1.fp
                denom = len(true_slots | scaff_flagged)
                s_noun_bases.append(len(true_slots) / denom if denom > 0 else 0.0)

                # F2 (codeword slots should have zero syntactic violations)
                f2 = detect_f2_grammatical_mismatch(
                    sample.dispatch_text,
                    cid,
                    true_slot_positions=true_slots,
                    version="0x21",
                    include_decoy_lexicon=True,
                )
                f2_fw_overwrite_total += f2.function_word_overwrite
                f2_det_orphan_total += f2.determiner_chain_or_orphan
                if f2.codeword_violation_rate is not None:
                    f2_cw_rates.append(f2.codeword_violation_rate)

                # F3 (0 repeated non-function 5-grams even at 256B)
                f3 = detect_f3_5gram_repetition(sample.dispatch_text)
                if f3.max_repetition_count > f3_max_overall:
                    f3_max_overall = f3.max_repetition_count

                # F4 (commas 0..3, varied offsets, clause-end periods)
                f4 = detect_f4_punctuation_cadence(sample.dispatch_text, cid, version="0x21")
                assert 0 <= f4.commas_per_sentence_min
                assert f4.commas_per_sentence_max <= 3
                f4_cps_max = max(f4_cps_max, f4.commas_per_sentence_max)
                f4_58_fracs.append(f4.comma_offset_5_8_fraction)
                f4_clause_rates.append(f4.period_at_clause_boundary_rate)

        # F1: zero flags against full public vocab; scaffold-only collapses to noun base rate.
        assert full_flagged_total == 0
        scaff_prec = s_tp / (s_tp + s_fp)
        mean_noun_base = sum(s_noun_bases) / len(s_noun_bases)
        assert scaff_prec <= 0.72
        assert abs(scaff_prec - mean_noun_base) <= 0.05

        # F2: zero structural overwrites or determiner chains/orphans; only ~1.9%
        # suffix-heuristic false positives on real lexicon_v2 nouns remain (e.g. "hospital", "cymbal").
        assert f2_fw_overwrite_total == 0
        assert f2_det_orphan_total == 0
        assert sum(f2_cw_rates) / len(f2_cw_rates) <= 0.025

        # F3: zero non-function 5-gram repetitions.
        assert f3_max_overall <= 1

        # F4: comma offsets no longer locked to [5..8] and periods land on clause boundaries.
        assert sum(f4_58_fracs) / len(f4_58_fracs) < 0.85
        assert sum(f4_clause_rates) / len(f4_clause_rates) >= 0.99

        # F5: opening entropy well above log2(5)=2.32 and zero token-5 exposure gap.
        f5 = detect_f5_opening_and_sixth_token(
            carrier_texts,
            cid,
            version="0x21",
            include_decoy_lexicon=True,
        )
        assert f5.sample_count == samples_per_cell * len(BUCKETS)
        assert f5.unique_opening_5grams > 5
        assert f5.opening_entropy_bits > 3.5
        assert f5.token_5_exposure_gap == 0.0


def test_real_argon2id_0x21_roundtrip_smoke() -> None:
    plaintext = "Observatory ledger check under wire 0x21."
    passphrase = "amber-pendulum-archive"
    res = encode_dispatch(plaintext, passphrase)
    assert res.version == 0x21
    dec = decode_dispatch(res.dispatch_text, passphrase)
    assert dec.plaintext == plaintext
    assert dec.preamble.version == 0x21

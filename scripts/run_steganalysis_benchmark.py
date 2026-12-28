#!/usr/bin/env python3
"""Standalone offline steganalysis benchmark runner for Sebald 2.0 (V.F.D.).

Generates:
  - ``tests/steganalysis/baselines/v0x20_baseline.json`` (default 50/cell = 1,200 dispatches;
    scales to ``--samples-per-cell 1000`` for Sprint 8 before/after audits)
  - Optionally ``tests/steganalysis/fixtures/frozen_v0x20_dispatch.json`` using
    unmodified RFC 9106 Argon2id (``--write-frozen-vector``)

Usage:
  .venv/bin/python scripts/run_steganalysis_benchmark.py --write-frozen-vector
  .venv/bin/python scripts/run_steganalysis_benchmark.py --samples-per-cell 1000
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sebald_core.crypto import BUCKET_SIZES, CARRIER_NEUTRAL_PROSE
from sebald_core.lexicon import LEXICON_V1_SHA256, LEXICON_V2_SHA256
from sebald_core.stego import decode_dispatch, encode_dispatch
from tests.steganalysis.detectors import (
    audit_collisions,
    detect_f1_membership,
    detect_f2_grammatical_mismatch,
    detect_f3_5gram_repetition,
    detect_f4_punctuation_cadence,
    detect_f5_opening_and_sixth_token,
    score_f1,
)
from tests.steganalysis.sampler import sample_v0x20_dispatch, sample_v0x21_dispatch
from tests.steganalysis.vocab import BENCHMARK_CARRIER_IDS, carrier_slug

DEFAULT_OUTPUT = REPO_ROOT / "tests" / "steganalysis" / "baselines" / "v0x20_baseline.json"
DEFAULT_FROZEN_VECTOR = (
    REPO_ROOT / "tests" / "steganalysis" / "fixtures" / "frozen_v0x20_dispatch.json"
)
DEFAULT_BUCKETS: tuple[int, ...] = tuple(BUCKET_SIZES[i] for i in sorted(BUCKET_SIZES))

FROZEN_PASSPHRASE = "synthetic-archival-test-passphrase-v0x20"
FROZEN_PLAINTEXT = "Archive check: north sundial register verified at dusk."
FROZEN_CARRIER_ID = CARRIER_NEUTRAL_PROSE
FROZEN_BUCKET_SIZE = 64
FROZEN_RNG_SEED = 0x200064


def write_frozen_vector(path: Path) -> dict[str, Any]:
    """Generate and self-verify the synthetic frozen 0x20 regression vector."""
    assert len(FROZEN_PLAINTEXT.encode("utf-8")) <= FROZEN_BUCKET_SIZE
    result = encode_dispatch(
        FROZEN_PLAINTEXT,
        FROZEN_PASSPHRASE,
        carrier_id=FROZEN_CARRIER_ID,
        bucket_override=FROZEN_BUCKET_SIZE,
        rng=random.Random(FROZEN_RNG_SEED),
    )
    decoded = decode_dispatch(result.dispatch_text, FROZEN_PASSPHRASE)
    assert decoded.plaintext == FROZEN_PLAINTEXT
    assert decoded.preamble.carrier_id == FROZEN_CARRIER_ID
    assert decoded.bucket_size == FROZEN_BUCKET_SIZE

    flagged = detect_f1_membership(result.dispatch_text, FROZEN_CARRIER_ID)
    true_slots = frozenset(result.preamble_positions) | frozenset(result.payload_positions)
    f1 = score_f1(flagged, true_slots, result.total_tokens)

    payload = {
        "schema_version": 1,
        "protocol_version": "0x20",
        "note": "Synthetic non-personal regression vector encrypted with real RFC 9106 Argon2id.",
        "passphrase": FROZEN_PASSPHRASE,
        "expected_plaintext": FROZEN_PLAINTEXT,
        "carrier_id": FROZEN_CARRIER_ID,
        "carrier_slug": carrier_slug(FROZEN_CARRIER_ID),
        "bucket_size": FROZEN_BUCKET_SIZE,
        "preamble_positions": list(result.preamble_positions),
        "payload_positions": list(result.payload_positions),
        "total_tokens": result.total_tokens,
        "dispatch_text": result.dispatch_text,
        "baseline_f1": asdict(f1),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def run_benchmark(
    *,
    carriers: tuple[int, ...],
    buckets: tuple[int, ...],
    samples_per_cell: int,
    seed: int,
    version: str = "0x20",
) -> dict[str, Any]:
    """Run F1–F5 & F7 across every (carrier, bucket) cell and aggregate metrics."""
    started = time.perf_counter()
    is_v2 = version == "0x21"
    sampler_fn = sample_v0x21_dispatch if is_v2 else sample_v0x20_dispatch

    collision_audits = {
        f"0x{cid:02x}": asdict(audit_collisions(cid))
        for cid in carriers
    }

    cells: dict[str, dict[str, Any]] = {}
    per_carrier_summary: dict[str, dict[str, Any]] = {}

    for cid in carriers:
        slug = carrier_slug(cid)
        c_key = f"0x{cid:02x}"
        cells[c_key] = {}

        c_f1_prec: list[float] = []
        c_f1_rec: list[float] = []
        c_f1_f1: list[float] = []
        c_f1s_prec: list[float] = []
        c_f1s_rec: list[float] = []
        c_f1s_f1: list[float] = []
        c_f1s_noun_base: list[float] = []
        c_f2_rate: list[float] = []
        c_f2_cw_rate: list[float] = []
        c_f3_max: list[int] = []
        c_f3_mean: list[float] = []
        c_f4_58: list[float] = []
        c_f4_clause: list[float] = []
        c_texts_all: list[str] = []

        for bucket in buckets:
            b_key = f"{bucket}B"
            tp = fp = fn = tn = 0
            precisions: list[float] = []
            recalls: list[float] = []
            f1s: list[float] = []
            base_rates: list[float] = []

            stp = sfp = sfn = stn = 0
            s_precisions: list[float] = []
            s_recalls: list[float] = []
            s_f1s: list[float] = []
            s_noun_bases: list[float] = []

            f2_violations: list[int] = []
            f2_rates: list[float] = []
            f2_cw_rates: list[float] = []
            f2_fw_ow = 0
            f2_non_noun = 0
            f2_det_orphan = 0

            f3_max_list: list[int] = []
            f3_mean_list: list[float] = []
            f3_excess_list: list[float] = []
            f3_repeated_distinct: list[int] = []

            f4_len_min: list[int] = []
            f4_len_max: list[int] = []
            f4_len_mean: list[float] = []
            f4_cps_min: list[int] = []
            f4_cps_max: list[int] = []
            f4_cps_mean: list[float] = []
            f4_58_fracs: list[float] = []
            f4_entropies: list[float] = []
            f4_clause_rates: list[float] = []
            f4_comma_offset_agg: Counter[int] = Counter()
            f4_cps_agg: Counter[int] = Counter()

            cell_texts: list[str] = []

            for s_idx in range(samples_per_cell):
                sample_seed = seed + (cid * 1_000_000) + (bucket * 1_000) + s_idx
                sample = sampler_fn(cid, bucket, seed=sample_seed)
                true_slots = sample.all_slot_positions
                cell_texts.append(sample.dispatch_text)
                c_texts_all.append(sample.dispatch_text)

                # F1 (full public vocab: for 0x21 this is scaffold ∪ lexicon_v2_nouns)
                flagged = detect_f1_membership(
                    sample.dispatch_text,
                    cid,
                    version=version,
                    include_decoy_lexicon=True,
                )
                f1 = score_f1(flagged, true_slots, sample.total_tokens)
                tp += f1.tp
                fp += f1.fp
                fn += f1.fn
                tn += f1.tn
                precisions.append(f1.precision)
                recalls.append(f1.recall)
                f1s.append(f1.f1)
                base_rates.append(f1.codeword_base_rate)

                if is_v2:
                    s_flagged = detect_f1_membership(
                        sample.dispatch_text,
                        cid,
                        version=version,
                        include_decoy_lexicon=False,
                    )
                    sf1 = score_f1(s_flagged, true_slots, sample.total_tokens)
                    stp += sf1.tp
                    sfp += sf1.fp
                    sfn += sf1.fn
                    stn += sf1.tn
                    s_precisions.append(sf1.precision)
                    s_recalls.append(sf1.recall)
                    s_f1s.append(sf1.f1)
                    # Noun-slot base rate = codewords / (codewords + decoys out of scaffold)
                    denom = len(true_slots | s_flagged)
                    s_noun_bases.append(len(true_slots) / denom if denom > 0 else 0.0)

                # F2
                f2 = detect_f2_grammatical_mismatch(
                    sample.dispatch_text,
                    cid,
                    true_slot_positions=true_slots,
                    version=version,
                    include_decoy_lexicon=True,
                )
                f2_violations.append(f2.total_violations)
                f2_rates.append(f2.violation_rate)
                if f2.codeword_violation_rate is not None:
                    f2_cw_rates.append(f2.codeword_violation_rate)
                f2_fw_ow += f2.function_word_overwrite
                f2_non_noun += f2.non_noun_in_noun_slot
                f2_det_orphan += f2.determiner_chain_or_orphan

                # F3
                f3 = detect_f3_5gram_repetition(sample.dispatch_text)
                f3_max_list.append(f3.max_repetition_count)
                f3_mean_list.append(f3.mean_repetition_count)
                f3_excess_list.append(f3.excess_repetition_ratio)
                f3_repeated_distinct.append(f3.repeated_distinct_5grams)

                # F4
                f4 = detect_f4_punctuation_cadence(sample.dispatch_text, cid, version=version)
                f4_len_min.append(f4.sentence_len_min)
                f4_len_max.append(f4.sentence_len_max)
                f4_len_mean.append(f4.sentence_len_mean)
                f4_cps_min.append(f4.commas_per_sentence_min)
                f4_cps_max.append(f4.commas_per_sentence_max)
                f4_cps_mean.append(f4.commas_per_sentence_mean)
                f4_58_fracs.append(f4.comma_offset_5_8_fraction)
                f4_entropies.append(f4.comma_offset_entropy_bits)
                f4_clause_rates.append(f4.period_at_clause_boundary_rate)
                f4_comma_offset_agg.update(f4.comma_offset_dist)
                f4_cps_agg.update(f4.commas_per_sentence_dist)

            f5 = detect_f5_opening_and_sixth_token(
                cell_texts,
                cid,
                version=version,
                include_decoy_lexicon=True,
            )

            n = samples_per_cell
            micro_prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            micro_rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            micro_f1 = (
                2.0 * micro_prec * micro_rec / (micro_prec + micro_rec)
                if (micro_prec + micro_rec) > 0
                else 0.0
            )

            cell_entry: dict[str, Any] = {
                "carrier_slug": slug,
                "bucket_size": bucket,
                "samples": n,
                "f1_membership": {
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "tn": tn,
                    "precision_micro": round(micro_prec, 6),
                    "recall_micro": round(micro_rec, 6),
                    "f1_micro": round(micro_f1, 6),
                    "precision_mean": round(sum(precisions) / n, 6),
                    "recall_mean": round(sum(recalls) / n, 6),
                    "f1_mean": round(sum(f1s) / n, 6),
                    "codeword_base_rate_mean": round(sum(base_rates) / n, 6),
                },
                "f2_grammar": {
                    "total_violations_mean": round(sum(f2_violations) / n, 4),
                    "violation_rate_mean": round(sum(f2_rates) / n, 6),
                    "codeword_violation_rate_mean": round(sum(f2_cw_rates) / len(f2_cw_rates), 6)
                    if f2_cw_rates
                    else 0.0,
                    "function_word_overwrite_total": f2_fw_ow,
                    "non_noun_in_noun_slot_total": f2_non_noun,
                    "determiner_chain_or_orphan_total": f2_det_orphan,
                },
                "f3_5gram_repetition": {
                    "max_repetition_count_overall": max(f3_max_list),
                    "max_repetition_count_mean": round(sum(f3_max_list) / n, 4),
                    "mean_repetition_count": round(sum(f3_mean_list) / n, 6),
                    "repeated_distinct_5grams_mean": round(sum(f3_repeated_distinct) / n, 4),
                    "excess_repetition_ratio_mean": round(sum(f3_excess_list) / n, 6),
                },
                "f4_punctuation": {
                    "sentence_len_min": min(f4_len_min),
                    "sentence_len_max": max(f4_len_max),
                    "sentence_len_mean": round(sum(f4_len_mean) / n, 4),
                    "commas_per_sentence_min": min(f4_cps_min),
                    "commas_per_sentence_max": max(f4_cps_max),
                    "commas_per_sentence_mean": round(sum(f4_cps_mean) / n, 4),
                    "commas_per_sentence_dist": {
                        str(k): f4_cps_agg[k] for k in sorted(f4_cps_agg)
                    },
                    "comma_offset_dist": {
                        str(k): f4_comma_offset_agg[k] for k in sorted(f4_comma_offset_agg)
                    },
                    "comma_offset_5_8_fraction_mean": round(sum(f4_58_fracs) / n, 6),
                    "comma_offset_entropy_bits_mean": round(sum(f4_entropies) / n, 6),
                    "period_at_clause_boundary_rate_mean": round(sum(f4_clause_rates) / n, 6),
                },
                "f5_opening_and_token5": asdict(f5),
            }

            if is_v2:
                s_micro_prec = stp / (stp + sfp) if (stp + sfp) > 0 else 0.0
                s_micro_rec = stp / (stp + sfn) if (stp + sfn) > 0 else 0.0
                s_micro_f1 = (
                    2.0 * s_micro_prec * s_micro_rec / (s_micro_prec + s_micro_rec)
                    if (s_micro_prec + s_micro_rec) > 0
                    else 0.0
                )
                f5_scaff = detect_f5_opening_and_sixth_token(
                    cell_texts,
                    cid,
                    version=version,
                    include_decoy_lexicon=False,
                )
                cell_entry["f1_membership_scaffold_only"] = {
                    "tp": stp,
                    "fp": sfp,
                    "fn": sfn,
                    "tn": stn,
                    "precision_micro": round(s_micro_prec, 6),
                    "recall_micro": round(s_micro_rec, 6),
                    "f1_micro": round(s_micro_f1, 6),
                    "precision_mean": round(sum(s_precisions) / n, 6),
                    "recall_mean": round(sum(s_recalls) / n, 6),
                    "f1_mean": round(sum(s_f1s) / n, 6),
                    "noun_slot_base_rate_mean": round(sum(s_noun_bases) / n, 6),
                }
                cell_entry["f5_opening_and_token5_scaffold_only"] = asdict(f5_scaff)
                c_f1s_prec.append(s_micro_prec)
                c_f1s_rec.append(s_micro_rec)
                c_f1s_f1.append(s_micro_f1)
                c_f1s_noun_base.append(sum(s_noun_bases) / n)

            cells[c_key][b_key] = cell_entry

            c_f1_prec.append(micro_prec)
            c_f1_rec.append(micro_rec)
            c_f1_f1.append(micro_f1)
            c_f2_rate.append(sum(f2_rates) / n)
            if f2_cw_rates:
                c_f2_cw_rate.append(sum(f2_cw_rates) / len(f2_cw_rates))
            c_f3_max.append(max(f3_max_list))
            c_f3_mean.append(sum(f3_mean_list) / n)
            c_f4_58.append(sum(f4_58_fracs) / n)
            c_f4_clause.append(sum(f4_clause_rates) / n)

        f5_carrier = detect_f5_opening_and_sixth_token(
            c_texts_all,
            cid,
            version=version,
            include_decoy_lexicon=True,
        )
        nb = len(buckets)
        summary: dict[str, Any] = {
            "carrier_slug": slug,
            "f1_precision_mean": round(sum(c_f1_prec) / nb, 6),
            "f1_recall_mean": round(sum(c_f1_rec) / nb, 6),
            "f1_score_mean": round(sum(c_f1_f1) / nb, 6),
            "f2_violation_rate_mean": round(sum(c_f2_rate) / nb, 6),
            "f2_codeword_violation_rate_mean": round(sum(c_f2_cw_rate) / len(c_f2_cw_rate), 6)
            if c_f2_cw_rate
            else 0.0,
            "f3_max_5gram_repetition_overall": max(c_f3_max),
            "f3_mean_5gram_repetition": round(sum(c_f3_mean) / nb, 6),
            "f4_comma_offset_5_8_fraction": round(sum(c_f4_58) / nb, 6),
            "f4_period_at_clause_boundary_rate": round(sum(c_f4_clause) / nb, 6),
            "f5_unique_opening_5grams": f5_carrier.unique_opening_5grams,
            "f5_opening_entropy_bits": round(f5_carrier.opening_entropy_bits, 6),
            "f5_token_5_in_filler_vocab_rate": round(f5_carrier.token_5_in_filler_vocab_rate, 6),
            "f5_token_5_exposure_gap": round(f5_carrier.token_5_exposure_gap, 6),
        }
        if is_v2:
            f5_carrier_scaff = detect_f5_opening_and_sixth_token(
                c_texts_all,
                cid,
                version=version,
                include_decoy_lexicon=False,
            )
            summary["f1_scaffold_only_precision_mean"] = round(sum(c_f1s_prec) / nb, 6)
            summary["f1_scaffold_only_recall_mean"] = round(sum(c_f1s_rec) / nb, 6)
            summary["f1_scaffold_only_score_mean"] = round(sum(c_f1s_f1) / nb, 6)
            summary["f1_noun_slot_base_rate_mean"] = round(sum(c_f1s_noun_base) / nb, 6)
            summary["f5_scaffold_only_token_5_exposure_gap"] = round(
                f5_carrier_scaff.token_5_exposure_gap, 6
            )
        per_carrier_summary[c_key] = summary

    elapsed = time.perf_counter() - started
    return {
        "meta": {
            "schema_version": 2 if is_v2 else 1,
            "protocol_version": version,
            "lexicon_v1_sha256": LEXICON_V1_SHA256,
            "lexicon_v2_sha256": LEXICON_V2_SHA256,
            "samples_per_cell": samples_per_cell,
            "total_dispatches": len(carriers) * len(buckets) * samples_per_cell,
            "carriers": [f"0x{cid:02x}" for cid in carriers],
            "buckets": list(buckets),
            "seed": seed,
            "elapsed_seconds": round(elapsed, 3),
        },
        "f7_collision_audit": collision_audits,
        "summary_by_carrier": per_carrier_summary,
        "cells": cells,
    }


def _parse_carriers(raw: str | None) -> tuple[int, ...]:
    if not raw:
        return BENCHMARK_CARRIER_IDS
    out: list[int] = []
    for part in raw.split(","):
        p = part.strip().lower()
        val = int(p, 16) if p.startswith("0x") else int(p)
        out.append(val)
    return tuple(out)


def _parse_buckets(raw: str | None) -> tuple[int, ...]:
    if not raw:
        return DEFAULT_BUCKETS
    return tuple(int(p.strip()) for p in raw.split(","))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Sebald 2.0 offline steganalysis benchmark.")
    parser.add_argument(
        "--version",
        choices=("0x20", "0x21"),
        default="0x20",
        help="Wire protocol version to benchmark (default: 0x20).",
    )
    parser.add_argument(
        "--samples-per-cell",
        type=int,
        default=50,
        help="Dispatches sampled per (carrier, bucket) cell (default: 50).",
    )
    parser.add_argument(
        "--carriers",
        type=str,
        default=None,
        help="Comma-separated carrier IDs (default: 0x00..0x05).",
    )
    parser.add_argument(
        "--buckets",
        type=str,
        default=None,
        help="Comma-separated bucket sizes in bytes (default: 32,64,128,256).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=202607,
        help="Base deterministic PRNG seed (default: 202607).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output JSON baseline report path.",
    )
    parser.add_argument(
        "--write-frozen-vector",
        action="store_true",
        help="Also regenerate tests/steganalysis/fixtures/frozen_v0x20_dispatch.json with real Argon2id.",
    )
    args = parser.parse_args(argv)

    if args.write_frozen_vector:
        fv = write_frozen_vector(DEFAULT_FROZEN_VECTOR)
        print(
            f"Wrote frozen vector {DEFAULT_FROZEN_VECTOR} "
            f"(F1 P={fv['baseline_f1']['precision']:.4f}, R={fv['baseline_f1']['recall']:.4f})"
        )

    carriers = _parse_carriers(args.carriers)
    buckets = _parse_buckets(args.buckets)
    report = run_benchmark(
        carriers=carriers,
        buckets=buckets,
        samples_per_cell=args.samples_per_cell,
        seed=args.seed,
        version=args.version,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"Wrote {args.output} "
        f"({report['meta']['total_dispatches']} dispatches in {report['meta']['elapsed_seconds']:.2f}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

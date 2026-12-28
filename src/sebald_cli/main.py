"""Sebald 2.0 CLI — ``encode``, ``decode``, ``capacity``, and ``formats`` (V.F.D.).

Passphrases are never accepted as CLI arguments. Use interactive ``getpass``
(default), ``--passphrase-stdin`` (paired with ``--input FILE``), or
``--passphrase-fd FD``.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from sebald_carriers import encode_with_carrier, get_carrier, list_carriers, resolve_carrier
from sebald_core.crypto import MAX_PLAINTEXT_BYTES, validate_passphrase
from sebald_core.errors import BudgetError, ConfigError, SebaldVerificationError
from sebald_core.passphrase import estimate_passphrase_strength
from sebald_core.stego import capacity_table, decode_dispatch
from sebald_core.tokenize import extract_dispatch_body


def _read_passphrase(args: argparse.Namespace) -> str:
    if args.passphrase_fd is not None:
        fd = args.passphrase_fd
        try:
            with os.fdopen(fd, "r", encoding="utf-8", closefd=False) as handle:
                raw = handle.readline()
        except OSError as exc:
            raise ConfigError(f"Unable to read passphrase from file descriptor {fd}.") from exc
        return raw.rstrip("\r\n")

    if args.passphrase_stdin:
        if args.input is None:
            raise ConfigError("--passphrase-stdin requires --input FILE.")
        return sys.stdin.readline().rstrip("\r\n")

    return getpass.getpass("Passphrase: ")


def _read_text_input(input_path: str | None) -> str:
    if input_path is None:
        return sys.stdin.read()
    try:
        return Path(input_path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Unable to read input file: {input_path}") from exc


def _write_text_output(output_path: str | None, content: str, *, trailing_newline: bool = True) -> None:
    payload = content + ("\n" if trailing_newline and not content.endswith("\n") else "")
    if output_path is None:
        sys.stdout.write(payload)
        return
    try:
        Path(output_path).write_text(payload, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise ConfigError(f"Unable to write output file: {output_path}") from exc


def _cmd_capacity(_args: argparse.Namespace) -> int:
    rows = capacity_table()
    header = (
        f"{'Tier':<10} {'Payload':>8} {'Wire':>8} {'Pay Slots':>10} "
        f"{'Pad':>4} {'Total':>6} {'Mean Words':>11} {'Worst Words':>12}"
    )
    print(header)
    print("-" * len(header))
    for row in rows:
        print(
            f"{row.name:<10} {row.max_plaintext_bytes:>6} B {row.wire_bytes:>6} B "
            f"{row.payload_slots:>10} {row.payload_pad_bits:>4} {row.total_slots:>6} "
            f"{row.mean_words:>11} {row.worst_case_words:>12}"
        )
    print("V.F.D. // CAPACITY FILED", file=sys.stderr)
    return 0


def _cmd_formats(_args: argparse.Namespace) -> int:
    header = f"{'ID':<6} {'Wire':<6} {'Slug':<16} {'Name':<32} {'Description':<52} {'Tags'}"
    print(header)
    print("-" * len(header))
    for carrier in list_carriers():
        info = carrier.info
        tags = ", ".join(info.aesthetic_tags)
        print(
            f"0x{info.carrier_id:02x}   0x{info.protocol_version:02x}   {info.slug:<16} {info.name:<32} "
            f"{info.description:<52} {tags}"
        )
    print("Note: custom (0xFE) preserves user prose via wire version 0x20 positional weaving (not 0x21 grammatical blending).")
    print("V.F.D. // FORMATS FILED", file=sys.stderr)
    return 0


def _cmd_encode(args: argparse.Namespace) -> int:
    carrier = resolve_carrier(args.format)
    if carrier.info.requires_cover_text and args.cover_file is None:
        raise ConfigError(
            f"Format '{carrier.info.slug}' (0x{carrier.info.carrier_id:02x}) requires --cover-file."
        )
    if not carrier.info.requires_cover_text and args.cover_file is not None:
        raise ConfigError(
            f"Format '{carrier.info.slug}' (0x{carrier.info.carrier_id:02x}) does not accept --cover-file."
        )

    cover_text = _read_text_input(args.cover_file) if args.cover_file is not None else None
    passphrase = _read_passphrase(args)
    plaintext = _read_text_input(args.input)

    # Validate non-empty passphrase and plaintext byte budget before strength check.
    validate_passphrase(passphrase)
    plaintext_len = len(plaintext.encode("utf-8"))
    if plaintext_len > MAX_PLAINTEXT_BYTES:
        raise BudgetError(
            f"Plaintext length ({plaintext_len} bytes) exceeds maximum {MAX_PLAINTEXT_BYTES} UTF-8 bytes."
        )

    assessment = estimate_passphrase_strength(passphrase)
    if assessment.is_weak:
        if not args.allow_weak_passphrase:
            guidance_text = " ".join(assessment.guidance)
            print(
                f"V.F.D. // WEAK PASSPHRASE: {assessment.label}. {guidance_text} "
                "Pass --allow-weak-passphrase to override.",
                file=sys.stderr,
            )
            return 2
        print(
            f"V.F.D. // ADVISORY: Proceeding with weak passphrase ({assessment.label}) "
            "via --allow-weak-passphrase.",
            file=sys.stderr,
        )

    result = encode_with_carrier(
        plaintext,
        passphrase,
        format_selector=args.format,
        cover_text=cover_text,
        bucket_override=args.bucket,
    )
    output_text = (
        extract_dispatch_body(result.dispatch_text)
        if args.body_only
        else result.dispatch_text
    )
    _write_text_output(args.output, output_text, trailing_newline=True)

    slug = get_carrier(result.carrier_id).info.slug
    stamp = f"V.F.D. // DISPATCH SEALED (bucket={result.bucket_size}B, words={result.total_tokens})"
    if args.telemetry:
        body_only_note = ", body_only=true" if args.body_only else ""
        stamp += (
            f" [wire=0x{result.version:02x}, "
            f"preamble={len(result.preamble_positions)}, "
            f"payload={len(result.payload_positions)}, "
            f"carrier=0x{result.carrier_id:02x}/{slug}{body_only_note}]"
        )
    if result.carrier_id == 0xFE:
        stamp += " (0xFE uses wire version 0x20 positional weaving)"
    print(stamp, file=sys.stderr)
    return 0


def _cmd_decode(args: argparse.Namespace) -> int:
    passphrase = _read_passphrase(args)
    dispatch_text = _read_text_input(args.input)
    decoded = decode_dispatch(dispatch_text, passphrase)
    _write_text_output(args.output, decoded.plaintext, trailing_newline=False)

    cid = decoded.preamble.carrier_id
    slug = get_carrier(cid).info.slug
    stamp = f"V.F.D. // FILED (bucket={decoded.bucket_size}B)"
    if args.telemetry:
        stamp += f" [wire=0x{decoded.preamble.version:02x}, carrier=0x{cid:02x}/{slug}]"
    print(stamp, file=sys.stderr)
    return 0


def _add_passphrase_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--passphrase-stdin",
        action="store_true",
        help="Read passphrase from stdin (requires --input FILE).",
    )
    group.add_argument(
        "--passphrase-fd",
        type=int,
        metavar="FD",
        help="Read passphrase from an open file descriptor.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sebald",
        description="Sebald 2.0 — local-first keyed steganographic dispatch tool (V.F.D.).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enc = sub.add_parser("encode", help="Encrypt and embed UTF-8 plaintext into archival prose.")
    enc.add_argument("--input", metavar="FILE", help="Read plaintext from FILE (default: stdin).")
    enc.add_argument("--output", metavar="FILE", help="Write dispatch prose to FILE (default: stdout).")
    enc.add_argument(
        "--format",
        default="neutral",
        metavar="FORMAT",
        help=(
            "Carrier slug or hex ID (e.g. correspondence, field-log, 0x02, 0xFE; default: neutral). "
            "Built-in carriers (0x00-0x05) encode as wire version 0x21; custom (0xFE) preserves user "
            "prose via wire version 0x20 positional weaving."
        ),
    )
    enc.add_argument(
        "--cover-file",
        default=None,
        metavar="FILE",
        help=(
            "UTF-8 cover prose FILE required for custom cover mode (--format custom / 0xFE; "
            "uses wire version 0x20 positional weaving over lexicon_v1 rather than 0x21 grammatical blending)."
        ),
    )
    enc.add_argument(
        "--bucket",
        type=int,
        choices=(32, 64, 128, 256),
        default=None,
        help="Optional explicit bucket size override in bytes.",
    )
    enc.add_argument(
        "--body-only",
        action="store_true",
        help=(
            "Strip document chrome and BEGIN/END DISPATCH BODY markers on framed "
            "carriers (0x01-0x05) to emit pure prose. No-op for unframed carriers (0x00/0xFE)."
        ),
    )
    enc.add_argument(
        "--allow-weak-passphrase",
        action="store_true",
        help="Permit encoding with a weak passphrase (prints an advisory warning to stderr).",
    )
    enc.add_argument("--telemetry", action="store_true", help="Print non-secret slot telemetry to stderr.")
    _add_passphrase_args(enc)
    enc.set_defaults(func=_cmd_encode)

    dec = sub.add_parser("decode", help="Extract, verify, and decrypt a Sebald 2.0 dispatch.")
    dec.add_argument("--input", metavar="FILE", help="Read dispatch prose from FILE (default: stdin).")
    dec.add_argument("--output", metavar="FILE", help="Write plaintext to FILE (default: stdout).")
    dec.add_argument("--telemetry", action="store_true", help="Print non-secret metadata to stderr.")
    _add_passphrase_args(dec)
    dec.set_defaults(func=_cmd_decode)

    cap = sub.add_parser("capacity", help="Display bucket tiers, slot counts, and cover word budgets.")
    cap.set_defaults(func=_cmd_capacity)

    fmts = sub.add_parser("formats", help="List registered media-format carriers, IDs, slugs, and descriptions.")
    fmts.set_defaults(func=_cmd_formats)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.func(args))
    except BudgetError as exc:
        print(f"V.F.D. // BUDGET EXCEEDED: {exc}", file=sys.stderr)
        return 2
    except ConfigError as exc:
        print(f"V.F.D. // CONFIGURATION ERROR: {exc}", file=sys.stderr)
        return 2
    except SebaldVerificationError:
        print("V.F.D. // VERIFICATION FAILED", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

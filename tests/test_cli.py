"""Subprocess and argument tests for the sebald CLI."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sebald_cli.main import build_parser


def _run_sebald(*args: str, stdin_text: str | None = None, pass_fd_text: str | None = None) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, "-m", "sebald_cli.main", *args]
    if pass_fd_text is not None:
        r_fd, w_fd = os.pipe()
        try:
            os.write(w_fd, (pass_fd_text + "\n").encode("utf-8"))
            os.close(w_fd)
            w_fd = -1
            return subprocess.run(
                [*cmd, "--passphrase-fd", str(r_fd)],
                input=stdin_text,
                capture_output=True,
                text=True,
                pass_fds=(r_fd,),
                check=False,
            )
        finally:
            os.close(r_fd)
            if w_fd >= 0:
                os.close(w_fd)

    return subprocess.run(
        cmd,
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_no_passphrase_argv_flag() -> None:
    parser = build_parser()
    for sub in ("encode", "decode"):
        with_flag = parser._subparsers._group_actions[0].choices[sub]
        option_strings = {opt for action in with_flag._actions for opt in action.option_strings}
        assert "--passphrase" not in option_strings


def test_cli_capacity_output() -> None:
    proc = _run_sebald("capacity")
    assert proc.returncode == 0
    for tier in ("Micro", "Standard", "Extended", "Maximum"):
        assert tier in proc.stdout
    assert "360" in proc.stdout
    assert "1956" in proc.stdout
    assert "V.F.D." in proc.stderr


def test_cli_encode_decode_roundtrip_via_file_and_passphrase_stdin(tmp_path: Path) -> None:
    secret_text = "Filed at the west observatory, room twelve."
    passphrase = "brass-pendulum-lantern-key"

    plain_file = tmp_path / "plain.txt"
    dispatch_file = tmp_path / "dispatch.txt"
    plain_file.write_text(secret_text, encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--input", str(plain_file),
        "--output", str(dispatch_file),
        "--passphrase-stdin",
        "--telemetry",
        stdin_text=passphrase + "\n",
    )
    assert enc.returncode == 0
    assert "DISPATCH SEALED" in enc.stderr
    assert passphrase not in enc.stderr
    assert secret_text not in enc.stderr
    assert dispatch_file.read_text(encoding="utf-8").strip() != ""

    dec = _run_sebald(
        "decode",
        "--input", str(dispatch_file),
        "--passphrase-stdin",
        stdin_text=passphrase + "\n",
    )
    assert dec.returncode == 0
    assert dec.stdout == secret_text
    assert "FILED" in dec.stderr
    assert passphrase not in dec.stderr


def test_cli_decode_wrong_passphrase_and_over_budget(tmp_path: Path) -> None:
    plain_file = tmp_path / "plain.txt"
    dispatch_file = tmp_path / "dispatch.txt"
    plain_file.write_text("short dispatch", encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--input", str(plain_file),
        "--output", str(dispatch_file),
        pass_fd_text="right-harbor-lantern-key",
    )
    assert enc.returncode == 0

    bad = _run_sebald(
        "decode",
        "--input", str(dispatch_file),
        pass_fd_text="wrong-pass",
    )
    assert bad.returncode == 1
    assert bad.stdout == ""
    assert "VERIFICATION FAILED" in bad.stderr
    assert "short dispatch" not in bad.stderr

    too_big = tmp_path / "big.txt"
    too_big.write_text("z" * 257, encoding="utf-8")
    over = _run_sebald(
        "encode",
        "--input", str(too_big),
        pass_fd_text="right-harbor-lantern-key",
    )
    assert over.returncode == 2
    assert "BUDGET EXCEEDED" in over.stderr


def test_cli_formats_lists_all_registered_carriers() -> None:
    proc = _run_sebald("formats")
    assert proc.returncode == 0
    for expected in ("0x00", "0x01", "0x02", "0x03", "0x04", "0x05", "0xfe"):
        assert expected in proc.stdout
    for slug in ("neutral", "correspondence", "field-log", "playbill", "culinary", "manifest", "custom"):
        assert slug in proc.stdout
    assert "0x21" in proc.stdout
    assert "0x20 positional weaving" in proc.stdout
    assert "V.F.D. // FORMATS FILED" in proc.stderr


def test_cli_encode_decode_by_slug_and_hex_id(tmp_path: Path) -> None:
    plain_file = tmp_path / "plain.txt"
    dispatch_file = tmp_path / "dispatch.txt"
    plain_file.write_text("Observatory note filed.", encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--format", "field-log",
        "--input", str(plain_file),
        "--output", str(dispatch_file),
        "--telemetry",
        pass_fd_text="ridge-observatory-beacon-key",
    )
    assert enc.returncode == 0
    assert "wire=0x21" in enc.stderr
    assert "carrier=0x02/field-log" in enc.stderr
    assert "BEGIN DISPATCH BODY" in dispatch_file.read_text(encoding="utf-8")

    dec = _run_sebald(
        "decode",
        "--input", str(dispatch_file),
        "--telemetry",
        pass_fd_text="ridge-observatory-beacon-key",
    )
    assert dec.returncode == 0
    assert dec.stdout == "Observatory note filed."
    assert "wire=0x21" in dec.stderr
    assert "carrier=0x02/field-log" in dec.stderr

    # Hex ID selector (case-insensitive)
    dispatch_hex = tmp_path / "dispatch_hex.txt"
    enc_hex = _run_sebald(
        "encode",
        "--format", "0X03",
        "--input", str(plain_file),
        "--output", str(dispatch_hex),
        "--telemetry",
        pass_fd_text="ridge-observatory-signal-key",
    )
    assert enc_hex.returncode == 0
    assert "carrier=0x03/playbill" in enc_hex.stderr

    dec_hex = _run_sebald(
        "decode",
        "--input", str(dispatch_hex),
        pass_fd_text="ridge-observatory-signal-key",
    )
    assert dec_hex.returncode == 0
    assert dec_hex.stdout == "Observatory note filed."


def test_cli_custom_cover_roundtrip_and_errors(tmp_path: Path) -> None:
    plain_file = tmp_path / "plain.txt"
    cover_file = tmp_path / "cover.txt"
    short_file = tmp_path / "short.txt"
    out_file = tmp_path / "custom.txt"
    plain_file.write_text("Brief custom cover check.", encoding="utf-8")

    cover_words = "The quiet harbour kept neat records every morning throughout autumn. " * 70
    cover_file.write_text(cover_words, encoding="utf-8")
    short_file.write_text("Only a handful of words.", encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--format", "custom",
        "--cover-file", str(cover_file),
        "--input", str(plain_file),
        "--output", str(out_file),
        "--telemetry",
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert enc.returncode == 0
    assert "wire=0x20" in enc.stderr
    assert "carrier=0xfe/custom" in enc.stderr
    assert "0x20 positional weaving" in enc.stderr
    assert "BEGIN DISPATCH BODY" not in out_file.read_text(encoding="utf-8")

    dec = _run_sebald(
        "decode",
        "--input", str(out_file),
        "--telemetry",
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert dec.returncode == 0
    assert dec.stdout == "Brief custom cover check."
    assert "wire=0x20" in dec.stderr
    assert "carrier=0xfe/custom" in dec.stderr

    # Missing --cover-file for custom format
    missing = _run_sebald(
        "encode",
        "--format", "custom",
        "--input", str(plain_file),
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert missing.returncode == 2
    assert "CONFIGURATION ERROR" in missing.stderr

    # --cover-file supplied for non-custom format
    extra = _run_sebald(
        "encode",
        "--format", "neutral",
        "--cover-file", str(cover_file),
        "--input", str(plain_file),
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert extra.returncode == 2
    assert "CONFIGURATION ERROR" in extra.stderr

    # Shortfall cover text
    short = _run_sebald(
        "encode",
        "--format", "0XFE",
        "--cover-file", str(short_file),
        "--input", str(plain_file),
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert short.returncode == 2
    assert "BUDGET EXCEEDED" in short.stderr
    assert "available_words=5" in short.stderr
    assert "required_words=" in short.stderr

    # Unknown format selector
    bogus = _run_sebald(
        "encode",
        "--format", "bogus",
        "--input", str(plain_file),
        pass_fd_text="custom-harbor-ledger-key",
    )
    assert bogus.returncode == 2
    assert "CONFIGURATION ERROR" in bogus.stderr


def test_cli_encode_body_only_roundtrip_and_zero_chrome(tmp_path: Path) -> None:
    secret_text = "Body-only field dispatch."
    plain_file = tmp_path / "plain.txt"
    body_file = tmp_path / "body_only.txt"
    plain_file.write_text(secret_text, encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--format", "field-log",
        "--body-only",
        "--input", str(plain_file),
        "--output", str(body_file),
        "--telemetry",
        pass_fd_text="stealth-field-ledger-pass",
    )
    assert enc.returncode == 0
    assert "carrier=0x02/field-log" in enc.stderr
    assert "body_only=true" in enc.stderr

    body_text = body_file.read_text(encoding="utf-8")
    assert body_text.strip() != ""
    assert "V.F.D." not in body_text
    assert "BEGIN DISPATCH BODY" not in body_text
    assert "END DISPATCH BODY" not in body_text

    dec = _run_sebald(
        "decode",
        "--input", str(body_file),
        "--telemetry",
        pass_fd_text="stealth-field-ledger-pass",
    )
    assert dec.returncode == 0
    assert dec.stdout == secret_text
    assert "carrier=0x02/field-log" in dec.stderr


def test_cli_encode_body_only_unframed_noop(tmp_path: Path) -> None:
    secret_text = "Neutral unframed check."
    plain_file = tmp_path / "plain.txt"
    out_file = tmp_path / "neutral_body.txt"
    plain_file.write_text(secret_text, encoding="utf-8")

    enc = _run_sebald(
        "encode",
        "--format", "neutral",
        "--body-only",
        "--input", str(plain_file),
        "--output", str(out_file),
        pass_fd_text="neutral-archival-noop-pass",
    )
    assert enc.returncode == 0

    dec = _run_sebald(
        "decode",
        "--input", str(out_file),
        pass_fd_text="neutral-archival-noop-pass",
    )
    assert dec.returncode == 0
    assert dec.stdout == secret_text


def test_cli_weak_passphrase_rejected_override_and_decode_unaffected(tmp_path: Path) -> None:
    secret_text = "Guardrail verification note."
    weak_pw = "alpha beta gamma"
    plain_file = tmp_path / "plain.txt"
    dispatch_file = tmp_path / "dispatch.txt"
    plain_file.write_text(secret_text, encoding="utf-8")

    # Rejected without --allow-weak-passphrase
    rejected = _run_sebald(
        "encode",
        "--input", str(plain_file),
        "--output", str(dispatch_file),
        pass_fd_text=weak_pw,
    )
    assert rejected.returncode == 2
    assert rejected.stdout == ""
    assert "WEAK PASSPHRASE" in rejected.stderr
    assert "--allow-weak-passphrase" in rejected.stderr
    assert weak_pw not in rejected.stderr
    assert secret_text not in rejected.stderr
    assert not dispatch_file.exists()

    # Over-budget still takes precedence over weak passphrase
    too_big = tmp_path / "big.txt"
    too_big.write_text("z" * 257, encoding="utf-8")
    over = _run_sebald(
        "encode",
        "--input", str(too_big),
        pass_fd_text=weak_pw,
    )
    assert over.returncode == 2
    assert "BUDGET EXCEEDED" in over.stderr

    # Allowed with --allow-weak-passphrase (prints advisory warning, never echoes passphrase)
    allowed = _run_sebald(
        "encode",
        "--input", str(plain_file),
        "--output", str(dispatch_file),
        "--allow-weak-passphrase",
        pass_fd_text=weak_pw,
    )
    assert allowed.returncode == 0
    assert "ADVISORY" in allowed.stderr
    assert "DISPATCH SEALED" in allowed.stderr
    assert weak_pw not in allowed.stderr
    assert dispatch_file.is_file()

    # Decode MUST NEVER be blocked by weak passphrase
    dec = _run_sebald(
        "decode",
        "--input", str(dispatch_file),
        pass_fd_text=weak_pw,
    )
    assert dec.returncode == 0
    assert dec.stdout == secret_text
    assert "FILED" in dec.stderr
    assert weak_pw not in dec.stderr

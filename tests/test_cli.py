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
    passphrase = "brass-pendulum-key"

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
        pass_fd_text="right-pass",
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
        pass_fd_text="right-pass",
    )
    assert over.returncode == 2
    assert "BUDGET EXCEEDED" in over.stderr

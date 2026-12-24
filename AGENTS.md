# AGENTS.md — Sebald 2.0 Workspace Governance

## Project Identity
- **Project:** Sebald 2.0 — a local-first Python 3.12+ keyed steganographic encoder/decoder and CLI with a dry, mid-century archival aesthetic ("Bureaucratic Nocturne").
- **Monogram:** Use `V.F.D.` without ever expanding it in code, comments, CLI output, or documentation.
- **Strict Negative Constraint:** Zero references, quotes, character names, titles, plots, or slogans from any fictional children's book series or television adaptation anywhere in source code, wordlists, filler prose, tests, or documentation.

## Target Environment (Ubuntu 24.04 LTS / PEP 668)
- Create `.venv` explicitly with `/usr/bin/python3 -m venv .venv` (system Python 3.12.3, bypassing Miniconda or other shadowed interpreters).
- Execute all Python, pip, CLI, and test commands via `.venv/bin/python`, `.venv/bin/pip`, `.venv/bin/sebald`, and `.venv/bin/pytest` only. Never modify system packages.
- Bind any future local web server strictly to `127.0.0.1` (never `0.0.0.0`).
- Zero external network calls, CDNs, remote fonts, or analytics at runtime. Everything operates strictly offline.

## Non-Negotiable Cryptographic Invariants
1. **No Custom Primitives:** Use vetted `pyca/cryptography` primitives (`AESGCM`, `Argon2id`, `HKDF`, `HMAC`). Keep dependency versions pinned in `pyproject.toml`.
2. **Pre-KDF Parameter Validation:** Validate `version`, `header_flags`, `reserved` bits (`== 0`), `mode`, `kdf_profile`, `bucket_id`, and `carrier_id` against an explicit allowlist **before** invoking `Argon2id`.
3. **Fresh Per-Message Randomness:** Generate `os.urandom(16)` salt and `os.urandom(12)` nonce on every encode call. Never reuse nonces.
4. **Authenticated Preamble (AAD):** Pass the exact 19-byte binary preamble (`version || header_flags || carrier_id || salt`) as AES-256-GCM Associated Data.
5. **Unified Verification Failure:** Wrong passphrase, tampered preamble, invalid carrier, non-zero reserved or trailing pad bits, truncated/missing slots, non-lexicon tokens, tampered ciphertext/tag, and bad inner padding must all raise `SebaldVerificationError("Verification failed.")` with `from None` without leaking which check failed.
6. **Zero Secret Persistence or Logging:** Never log, print, persist, or include passphrases or plaintexts in exception messages, tracebacks, CLI argv flags, or temp files.
7. **Passphrase-Independent Preamble Slots:** Preamble/salt word positions must never be derived from the raw passphrase.

## Sprint Workflow
- Always inspect the workspace and produce a scoped Implementation Plan artifact before editing files on a new sprint.
- Maintain typed modules under `src/` and comprehensive adversarial coverage under `tests/`.
- Run `.venv/bin/pytest -v` and a negative-constraint audit at every sprint exit gate.

# Sebald 2.0

[![Version: v1.2.0](https://img.shields.io/badge/Version-v1.2.0-2c3e50?style=flat-square)](#repository-layout--roadmap)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![TypeScript + WASM](https://img.shields.io/badge/TypeScript%20%2B%20WASM-web%2F-3178C6?style=flat-square&logo=typescript&logoColor=white)](#static-client-side-web-app-web-v120)
[![pyca/cryptography 51.0.1](https://img.shields.io/badge/pyca%2Fcryptography-51.0.1-6b5b45?style=flat-square)](https://cryptography.io/)
[![KDF: Argon2id](https://img.shields.io/badge/KDF-Argon2id%20(RFC%209106)-4a5568?style=flat-square)](https://datatracker.ietf.org/doc/html/rfc9106)
[![Cipher: AES-256-GCM](https://img.shields.io/badge/Cipher-AES--256--GCM-8b6f47?style=flat-square)](#cryptographic-architecture)
[![Tests: pytest 9.2.0](https://img.shields.io/badge/Tests-pytest%209.2.0-0A9EDC?style=flat-square&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![FastAPI 0.168.4](https://img.shields.io/badge/FastAPI-0.168.4-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Uvicorn 0.58.0](https://img.shields.io/badge/Uvicorn-0.58.0-499848?style=flat-square)](https://www.uvicorn.org/)
[![Runtime: Local-First | Offline](https://img.shields.io/badge/Runtime-Local--First%20%7C%20Offline-2f363d?style=flat-square)](#threat-model-t0t2--steganalysis-report)
[![World: Quiet Here](https://img.shields.io/badge/World-Quiet%20Here-2f363d?style=flat-square)](#)

**Sebald 2.0** (`v1.2.0`) is a local-first authenticated encryption and linguistic steganography suite shipping both a Python 3.12+ CLI / loopback FastAPI web app and a zero-knowledge static browser client (`web/`, TypeScript + Web Crypto + single-threaded WASM `Argon2id`). It preserves the dry, mid-century charm of concealing dispatches inside curiously formal archival documents while separating cryptographic confidentiality from steganographic obscurity.

Classic fixed-stride null ciphers fail the moment an observer tests regular word intervals after an obvious cue: plaintext spills out immediately. Sebald 2.0 encrypts every dispatch first with vetted symmetric authenticated encryption (`Argon2id` + `HKDF-SHA256` + `AES-256-GCM`), then embeds the resulting authenticated wire frame across a per-message permuted 2,048-word lexicon using keyed variable strides—rendered as grammatical `0x21` singular-noun cover prose across all six built-in archival carriers (`0x00`–`0x05`), or woven into your own prose via `0x20` Custom Cover Mode (`0xFE`).

---

## Cryptographic Architecture

All primitives are sourced directly from pinned `pyca/cryptography` (`51.0.1`). Zero custom cryptographic primitives are implemented.

### 1. Binary Preamble (19 Bytes = 152 Bits)

Every dispatch opens with a 19-byte public preamble packed into 14 canonical 11-bit lexicon slots (`14 × 11 = 154 bits`, leaving 2 trailing zero pad bits strictly verified on decode). The entire 19-byte preamble is passed verbatim as **AES-256-GCM Associated Data (AAD)**.

```text
+-----------------+---------------+---------------+------------------------------------+
| Byte 0 (8 b)    | Byte 1 (8 b)  | Byte 2 (8 b)  | Bytes 3..18 (128 b / 16 bytes)     |
| version=0x21|20 | header_flags  | carrier_id    | salt = os.urandom(16)              |
+-----------------+---------------+---------------+------------------------------------+
  0x21 = built-in carriers (0x00..0x05) over lexicon_v2_nouns.txt (grammatical cover)
  0x20 = Custom Cover (0xFE) and legacy decode over lexicon_v1.txt

Byte 1 — header_flags (MSB bit 7 -> LSB bit 0):
  bit:     7         6   5   4         3   2         1   0
       +--------+-----------------+-----------+-----------+
       |  mode  |   kdf_profile   | reserved  | bucket_id |
       |  (1b)  |      (3b)       |   (2b)    |   (2b)    |
       +--------+-----------------+-----------+-----------+
         0=sym    000=Argon2id P0   MUST=00     00 =  32 B (Micro)
         1=PQC*   001..111=reject   else reject 01 =  64 B (Standard)
                                                10 = 128 B (Extended)
                                                11 = 256 B (Maximum)
         (*mode=1 reserved for future post-v1.x hybrid ML-KEM-768 track; rejected pre-KDF in v1.x)
```

### 2. Pre-KDF Allowlist Gate

Before `Argon2id` is ever invoked, `resolve_preamble_pre_kdf()` performs dual-version allowlist resolution in order:
1. Attempt **`0x21`** decoding over `lexicon_v2_nouns.txt`, requiring `version == 0x21`, `mode == 0`, `kdf_profile == 0`, `reserved == 0`, `bucket_id ∈ {0, 1, 2, 3}`, and `carrier_id ∈ {0x00..0x05}`. Combinations such as `(0x21, 0xFE)` are rejected pre-KDF with `0` `Argon2id` calls.
2. Otherwise attempt **`0x20`** decoding over `lexicon_v1.txt`, requiring `version == 0x20`, `mode == 0`, `kdf_profile == 0`, `reserved == 0`, `bucket_id ∈ {0, 1, 2, 3}`, and `carrier_id ∈ {0x00..0x05, 0xFE}`.

Crafted or corrupted headers are rejected immediately without spending memory or CPU on key derivation.

### 3. Key Derivation & Domain Separation

* **Root Key (Profile 0 — RFC 9106 Memory-Constrained Baseline):**
  `Argon2id(salt=16B, iterations=3, memory_cost=65536 KiB, lanes=4, length=32)`
* **HKDF-SHA256 Subkey Expansion (3 × 32-byte domain-separated keys):**
  * `enc_key` (`info = b"sebald-2.0/enc-key"`) — AES-256-GCM encryption and authentication
  * `stride_key` (`info = b"sebald-2.0/stride-key"`) — keyed variable hop distances in `[3, 9]`
  * `lex_perm_key` (`info = b"sebald-2.0/lex-perm-key"`) — deterministic per-message Fisher-Yates permutation of the 2,048-word lexicon

### 4. Bucket-Padded Wire Frame

Plaintexts up to **256 UTF-8 bytes** are length-prefixed and zero-padded to the smallest fitting bucket tier `B ∈ {32, 64, 128, 256}` (unless explicitly overridden to a larger tier):

```text
Inner Plaintext (2 + B bytes):
  uint16_be(byte_len) || utf8_plaintext || 0x00 * (B - byte_len)

AES-256-GCM Wire Frame (B + 30 bytes):
  nonce (12 B, os.urandom(12)) || ciphertext (2 + B bytes) || auth_tag (16 B)
  AAD = exact 19-byte binary preamble
```

### 5. Non-Negotiable Invariants

1. **Fresh Per-Message Randomness:** Every encode generates fresh `os.urandom(16)` salt and `os.urandom(12)` nonce; repeated encodes of identical plaintext and passphrase produce completely distinct dispatches.
2. **Passphrase-Independent Preamble Slots:** Preamble word positions are fixed and independent of the passphrase, preventing salt-oracle bypasses before Argon2id.
3. **Unified Verification Failure:** Wrong passphrases, tampered preambles, invalid carriers, non-zero reserved or trailing pad bits, malformed boundary markers, truncated text, non-lexicon tokens, tampered ciphertext/tags, and non-zero inner padding all raise one identical `SebaldVerificationError("Verification failed.")` with `from None`.
4. **Zero Secret Persistence or Logging:** Passphrases are never accepted as CLI argv flags and never appear in exception messages, telemetry, or tracebacks.

---

## Steganographic Codec & Lexicon

### Versioned 2,048-Word Lexicons (11 Bits per Slot)

Both lexicons ship offline under `src/sebald_core/data/` (single-source bundled into `web/` via Vite at build time), contain strictly 2,048 unique lowercase ASCII words matching `^[a-z]+$` sorted ascending, and are integrity-verified on every load via constant-time comparison:

* **`lexicon_v2_nouns.txt` (`0x21` grammatical cover, carriers `0x00`–`0x05`):** Countable singular nouns matching natural noun-slot contexts in bridge grammars.
  `LEXICON_V2_SHA256 = f0f19632da2bb06e0ae4ac2911c36af500f4b7f08b77cf2e679faac43e88d73f`
* **`lexicon_v1.txt` (`0x20` legacy decode & `0xFE` Custom Cover Mode):** Original balanced archival vocabulary.
  `LEXICON_V1_SHA256 = a629cb8fbafed3b0177c7c77b01d203f767d902c28c4b11c87c52cd3de20b74a`

### `0x21` Length-Indexed Bridge Grammar

* Built-in carriers (`0x00`–`0x05`) render prose via deterministic, length-indexed bridge grammars (`sebald_core/grammar.py`, mirrored identically in `web/src/core/grammar.ts` and verified by `grammar_parity.test.ts`).
* Non-codeword noun slots are filled with **decoy nouns** drawn from `lexicon_v2_nouns.txt` (eliminating blind lexicon-membership filtering), paired with **vowel-agnostic determiners** (zero bare `a`/`an` collisions), **clause-aware punctuation** (breaking fixed comma-offset cadences and ending sentences at clause boundaries), and **zero non-function 5-gram repeats**.

### 11-Bit Big-Endian Packing & Bias-Free Strides

* **Preamble Cadence:** 14 slots drawn from the canonical unpermuted lexicon at fixed stride `6` (0-based token indices `5, 11, 17, ..., 83`), preceded by 5 natural opening words—no fixed trigger words required.
* **Payload Cadence:** Drawn from the `lex_perm_key`-shuffled lexicon (Fisher-Yates via HMAC-SHA256 `uint16_be` rejection sampling) at keyed variable hops in `[3, 9]` (`mean = 6`), sampled via HMAC-SHA256 byte rejection (`byte < 252`, zero modulo bias).
* **Self-Verification:** Every encode runs its own rendered output back through `extract_dispatch_body()` + `tokenize()` before returning to guarantee exact slot alignment.

### Capacity & Cover Prose Budget

| Tier | Max Plaintext | Wire Frame (`B+30`) | Payload Slots (Pad Bits) | Total Slots | Mean Words | Worst-Case Words |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Micro** | 32 B | 62 B | 46 (10b) | 60 | ~360 | 498 |
| **Standard** | 64 B | 94 B | 69 (7b) | 83 | ~498 | 705 |
| **Extended** | 128 B | 158 B | 115 (1b) | 129 | ~774 | 1,119 |
| **Maximum** | 256 B | 286 B | 208 (0b) | 222 | ~1,332 | 1,956 |

### Copy-Paste Tokenizer & Body Boundaries

To survive chat apps, email clients, and rich-text editors, encoder and decoder share a single canonical pipeline (`sebald_core/tokenize.py`):

* **Body Boundary Markers:** Framed carriers (`0x01`–`0x05`) wrap prose between `--- BEGIN DISPATCH BODY ---` and `--- END DISPATCH BODY ---`. Decoding works identically whether you paste the **entire formatted document** or **only the body text**; malformed, partial, reversed, or duplicate markers fail uniformly.
* **Normalization:** Unicode NFKC normalization, invisible-character stripping (`\u00ad`, `\u200b`–`\u200d`, `\ufeff`), smart quotes and Unicode dashes mapped to ASCII, hyphen/dash runs collapsed to spaces, whitespace collapsed, and only leading/trailing Unicode punctuation/symbols stripped per token (preserving contractions and accented letters in Custom Cover drafts).

---

## Media-Format Carriers

| Carrier ID | Wire | CLI Slug | Format Name | Framing | Description |
| :---: | :---: | :--- | :--- | :---: | :--- |
| `0x00` | `0x21` | `neutral` | Neutral Archival Prose | Unframed | Grammatical neutral archival prose over `lexicon_v2_nouns.txt` |
| `0x01` | `0x21` | `correspondence` | Archival Correspondence | Framed | Typed mid-century office memorandum with filing ref and sign-off |
| `0x02` | `0x21` | `field-log` | Naturalist Field Log | Framed | Observatory and expedition notebook with weather and botanical notes |
| `0x03` | `0x21` | `playbill` | Theatrical Playbill / Critique | Framed | Opening-night programme notice and dry, unimpressed arts column |
| `0x04` | `0x21` | `culinary` | Culinary Notice / Recipe Card | Framed | Oddly formal household provisioning sheet and pantry card |
| `0x05` | `0x21` | `manifest` | Inventory Manifest / Errata Slip | Framed | Warehouse audit catalog addendum with crate notes and errata framing |
| `0xFE` | `0x20` | `custom` | Custom Cover Mode | Unframed | Weaves codewords into user-supplied prose via `0x20` positional weaving, preserving punctuation & casing |

---

## Installation (Ubuntu 24.04 LTS / Python 3.12+)

Sebald 2.0 respects PEP 668 and installs strictly inside a local virtual environment:

```bash
/usr/bin/python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
```

Run the full test suite (including unpatched RFC 9106 Argon2id and CLI subprocess tests):

```bash
.venv/bin/pytest -v
```

---

## CLI Usage

Passphrases are never passed on the command line (so they never leak into shell history or `ps`). By default, `sebald` prompts interactively via `getpass`; for scripting, use `--passphrase-stdin` (paired with `--input FILE`) or `--passphrase-fd FD`.

```bash
# Inspect bucket tiers and cover word budgets
.venv/bin/sebald capacity

# List registered archival formats
.venv/bin/sebald formats

# Encode a dispatch using a curated carrier (slug or hex ID)
printf "Meet at the north sundial at dusk." \
  | .venv/bin/sebald encode --format field-log --telemetry --output dispatch.txt

# Permit a weak passphrase explicitly (advisory warning written to stderr; never echoed)
printf "Meet at the north sundial at dusk." \
  | .venv/bin/sebald encode --format field-log --allow-weak-passphrase --output dispatch.txt

# Stealth / body-only export (strips V.F.D. headers and BEGIN/END DISPATCH BODY markers)
printf "Meet at the north sundial at dusk." \
  | .venv/bin/sebald encode --format field-log --body-only --telemetry --output body_only.txt

# Decode either full framed output or body-only prose (carrier is authenticated automatically)
.venv/bin/sebald decode --input body_only.txt --telemetry

# Encode into your own cover text (Custom Cover Mode, 0xFE)
.venv/bin/sebald encode --format custom --cover-file my_draft.txt --input secret.txt --output woven.txt
```

Non-secret administrative stamps are written to `stderr` (`V.F.D. // DISPATCH SEALED`, `V.F.D. // FILED`, `V.F.D. // VERIFICATION FAILED`, `V.F.D. // BUDGET EXCEEDED`), keeping `stdout` strictly clean for piping. `--body-only` is a safe no-op on unframed carriers (`0x00` `neutral`, `0xFE` `custom`).

---

## Local Web App (`sebald-web`)

Sebald 2.0 ships a loopback-only FastAPI Dispatch Desk UI (`127.0.0.1:8765`) with zero external network calls, CDNs, or remote fonts:

```bash
# Start on default port 8765 (strictly bound to 127.0.0.1)
./scripts/run_local.sh

# Override port via environment variable or CLI flag
PORT=9000 ./scripts/run_local.sh
./scripts/run_local.sh --port 9000
```

`scripts/run_local.sh` validates `--port` and refuses any non-loopback `--host` before checking `.venv/bin/sebald-web` (printing Ubuntu 24.04 PEP 668 setup instructions if `.venv` is not yet initialized).

* **Dual Switchable Themes:** *Gaslight Room* (dark charcoal & brass) and *Archival Folio* (parchment & iron-gall ink).
* **Live Budget Meter & Protocol Telemetry:** Real-time UTF-8 byte counter and bucket tier indicator (`Micro` / `Standard` / `Extended` / `Maximum`) with explicit over-budget handling above 256 B, plus `0x21`/`0x20` wire protocol telemetry on encode and decode.
* **Offline Passphrase Strength Meter (WS6):** Live local-only strength meter beneath the Encode passphrase field with an explicit weak-passphrase confirmation toggle (`allow_weak_passphrase`); zero server keystroke calls, zero secret persistence, and Decode is never blocked.
* **Reveal Cadence Preview:** Local-only client-side highlighter distinguishing preamble slots (14) from payload slots without altering exported text.
* **Stealth Copy Body Only:** Alongside `Copy`, copies strictly the body prose without `V.F.D.` headers or boundary markers (enabled for framed carriers `0x01`–`0x05`; disabled with tooltip on unframed carriers `0x00`/`0xFE`).
* **Offline Exports:** Download `.txt`, `.md`, or printable `Folio .html` cards directly in the browser.
* **Security UX:** OpenAPI/Swagger/ReDoc routes are disabled, `Cache-Control: no-store` is set on `/api/encode` and `/api/decode`, strict `Content-Security-Policy: default-src 'self'` headers are enforced, passphrase fields use `autocomplete="off"` (cleared on Wipe Desk or tab switch), and zero secrets are logged or stored in `localStorage`/`sessionStorage`.

---

## Static Client-Side Web App (`web/`, `v1.2.0`)

Sebald 2.0 also ships a standalone, 100% client-side TypeScript + Vite Dispatch Desk UI in `web/` that runs entirely in the browser via Web Crypto (`AES-256-GCM`, `HKDF-SHA256`, `HMAC-SHA256`) and single-threaded WASM `Argon2id` inside a dedicated module Web Worker—with zero backend and zero outbound network calls after initial load.

```bash
cd web
npm ci
npm run typecheck
npm run build
npm test

# Serve the production bundle locally on 127.0.0.1
npm run preview
```

* Full visual and functional parity with the `v1.2.0` Dispatch Desk: *Gaslight Room* & *Archival Folio* themes (`localStorage["vfd-theme"]` only), live UTF-8 byte/bucket meter, offline passphrase strength meter & weak-passphrase confirmation toggle, all 7 media-format carriers (`0x00`–`0x05` on `0x21`, `0xFE` on `0x20`), `0x21`/`0x20` protocol telemetry, **Reveal Cadence** highlighter, **Copy Body Only**, and `.txt`/`.md`/`Folio .html` exports.
* Production static hosting is configured at the repo root via `firebase.json` (`hosting.public: "web/dist"`) with strict CSP (`'wasm-unsafe-eval'`, `default-src 'self'`, `worker-src 'self'`, `frame-ancestors 'none'`), `nosniff`, `no-referrer`, and `Permissions-Policy`.
* Deployment and UAT runbook: [docs/HOSTING_HANDOFF.md](docs/HOSTING_HANDOFF.md).

---

## Threat Model (T0–T2) & Steganalysis Report

### T0 / T1 / T2 Threat Model

| Tier | Adversary Profile | Outcome (`0x21` Built-In Carriers `0x00`–`0x05`) | Notes & Limits |
| :--- | :--- | :--- | :--- |
| **T0** | Casual human reader scanning prose | **Passes** | Grammatical singular-noun cover (`lexicon_v2_nouns.txt`) and length-indexed bridge grammars read as dry mid-century archival prose with zero plaintext leakage. |
| **T1** | Blind statistical analyst without repo access | **Passes** | Blind F1 membership detection drops from `0.9966` to `0.0000`, 5-gram excess repetition drops to `0.0000`, fixed comma cadence (`5–8`) is eliminated, and token-5 exposure gap drops to `0.0000`. |
| **T2** | Kerckhoffs analyst with public repo access | **Confidentiality holds** | `Argon2id` + `HKDF-SHA256` + `AES-256-GCM` protects confidentiality. By design (Invariant 7), the fixed-cadence public preamble (`5, 11, ..., 83`) exposes `version`, `carrier_id`, and `bucket_id` to prevent passphrase-derived salt-oracle attacks. Scaffold-only F1 upper bound is `0.7139` (bounded by grammatical noun-slot base rate). |

**Custom Cover Mode (`0xFE`) Disclosure:** User-supplied prose (`--format custom` / `0xFE`) remains on wire version `0x20` positional weaving over `lexicon_v1.txt` rather than `0x21` grammatical blending. Both wire versions decode seamlessly and interchangeably across Python and TypeScript.

**Passphrase Strength Guardrails (WS6):** Encode paths (CLI, local FastAPI `POST /api/encode`, static Web UI / Worker) run a zero-dependency, offline, deterministic strength estimator (Python + TypeScript + `app.js` parity). Weak passphrases require explicit override (`--allow-weak-passphrase` in CLI; confirmation checkbox / `allow_weak_passphrase: true` in Web UI & API; dedicated `"WEAK_PASSPHRASE"` code). Neither passphrases nor exact numeric scores are ever echoed or logged. **Decode paths never block weak passphrases.**

### Quantitative Before (`0x20`) vs. After (`0x21`) Steganalysis Report

Measured offline from committed baselines [v0x20_baseline.json](tests/steganalysis/baselines/v0x20_baseline.json) (`24` cells × `50` = **`1,200` dispatches**) and [v0x21_report.json](tests/steganalysis/baselines/v0x21_report.json) (`24` cells × `1,000` = **`24,000` dispatches**):

| Detector / Signal | Before (`0x20`, `1,200` dispatches) | After (`0x21`, `24,000` dispatches) | Outcome |
| :--- | :---: | :---: | :--- |
| **F1 Lexicon Membership F1 (blind/global)** | `0.9966` (`0.9951–0.9983`) | **`0.0000`** | Eliminated |
| **F1 Scaffold-Only F1 (Kerckhoffs upper bound)** | — *(baseline `0.9966`)* | `0.7139` (`0.7075–0.7199`) | Bounded by noun-slot base rate |
| **F2 Grammar Violation Rate (mean)** | `0.0416` (`0.0295–0.0532`) | **`0.0058`** (`0.0055–0.0065`) | **−86%** |
| **F2 Determiner Chain/Orphan Violations** | `13,631` total | **`0`** total | Eliminated |
| **F2 Function-Word Overwrites** | `6,954` total | **`0`** total | Eliminated |
| **F3 Excess 5-Gram Repetition Ratio (mean)** | `0.0523` (`0.0206–0.0910`) | **`0.0000`** | Eliminated |
| **F3 Max 5-Gram Repetition Count (overall)** | `9` | **`1`** | Eliminated |
| **F4 Comma Offset 5–8 Fraction (mean)** | `1.0000` | **`0.3247`** (`0.3024–0.3494`) | Fixed cadence broken |
| **F4 Comma Offset Entropy (bits, mean)** | `1.9345` (`1.8871–1.9776`) | **`3.7304`** (`3.4405–3.9730`) | **+1.80 bits** |
| **F4 Period at Clause Boundary Rate (mean)** | `0.0502` (`0.0428–0.0616`) | **`1.0000`** | Natural sentence closure |
| **F5 Token-5 Exposure Gap (mean)** | `1.0000` | **`0.0000`** | Eliminated (global) |
| **F5 Opening 5-Gram Entropy (bits)** | `2.2539` (`2.1340–2.3019`) | **`9.9222`** (`9.9050–9.9478`) | **+7.67 bits** |
| **F5 Unique Opening 5-Grams per cell** | `5` | **`970–991`** (of `1,000`) | Near-unique openings |

**What Sebald 2.0 protects against:**
* Casual and passive inspection of prose (zero plaintext leakage).
* Fixed-stride and cue-word extraction scripts (keyed `[3, 9]` variable strides + per-message lexicon permutation).
* Salt-oracle bypasses prior to Argon2id.
* Tampering, truncation, carrier-header spoofing, and partial edits (full 19-byte preamble authenticated via AES-256-GCM AAD).
* Grover's algorithm speedup on the symmetric layer (256-bit keys across AES-256-GCM, HKDF-SHA256, and HMAC-SHA256).

**What Sebald 2.0 explicitly does *not* claim:**
* **Active neural / LLM perplexity steganalysis:** Automated language-model detectors may still detect syntactic regularity in template-driven prose. Sebald 2.0 provides strong cryptographic confidentiality with archival obfuscation—not nation-state covert deniability.
* **Bucket-tier hiding:** Bucket padding conceals exact length within 32B / 64B / 128B / 256B tiers, not which tier was selected.
* **Compromised endpoints or weak passphrases:** Local keyloggers or weak passphrases (when explicitly overridden) undermine any local encryption scheme.

---

## Repository Layout & Roadmap

```text
scripts/
  run_local.sh                   # Loopback-only 127.0.0.1 launcher for Ubuntu 24.04 (.venv/bin/sebald-web)
  export_interop_vectors.py      # Deterministic 0x20 & 0x21 Python -> TS interop vector generator
  run_steganalysis_benchmark.py  # Offline F1-F5 & F7 steganalysis benchmark runner
src/
  sebald_core/                   # Preamble, Argon2id/HKDF/AES-GCM, lexicons (v1 & v2), grammar.py, passphrase.py, stego.py, tokenize.py
    data/
      lexicon_v1.txt             # Locked 2,048-word archival lexicon (0x20 legacy & 0xFE Custom Cover)
      lexicon_v2_nouns.txt       # Locked 2,048-word countable singular-noun lexicon (0x21 built-in carriers)
  sebald_carriers/               # Carrier protocol, registry, 5 curated V.F.D. formats, Custom Cover weaver
  sebald_cli/                    # argparse CLI (encode [--body-only] [--allow-weak-passphrase], decode, capacity, formats)
  sebald_web/                    # FastAPI loopback server (127.0.0.1), offline Dispatch Desk UI, templates & static assets
tests/                           # Adversarial crypto, passphrase, lexicon, tokenizer, carrier, stego, CLI, web API, and launcher tests
  steganalysis/                  # F1-F5/F7 detectors, baselines (v0x20_baseline.json, v0x21_report.json), frozen 0x20 fixture
  vectors/                       # Deterministic golden interop vectors (v1_interop.json, v2_interop.json)
docs/
  PROJECT_OVERVIEW.md
  HOSTING_HANDOFF.md             # Firebase Hosting deployment & verification runbook (whalegames.net)
firebase.json                    # Root Firebase Hosting config (strict CSP, security & cache headers)
web/                             # Standalone v1.2.0 client-side Vite + TypeScript + WASM Argon2id Dispatch Desk
  index.html                     # Bureaucratic Nocturne UI shell
  src/                           # core/ (incl. grammar.ts, passphrase.ts), carriers/, worker/, ui/, styles.css, main.ts
  tests/                         # Interop vectors, grammar/passphrase parity, crypto, carrier, worker & static/hosting audits
```

* **Sprint 1 — Core Crypto, Stego Codec, Lexicon & CLI:** Complete (`67` tests)
* **Sprint 2 — Media-Format Carriers, Custom Cover & CLI `--format`:** Complete (`92` tests)
* **Sprint 3 — Local Loopback Web App (`sebald_web`):** Complete (`121` tests) — FastAPI on `127.0.0.1`, offline-only Dispatch Desk UI, Gaslight Room & Archival Folio themes, Reveal Cadence preview, `.txt`/`.md`/`.html` export
* **Sprint 4 — `v1.0.0` Hardening, Stealth Export & Packaging:** Complete (`126` tests) — CLI `--body-only`, Web UI **Copy Body Only**, `scripts/run_local.sh`, `1.0.0` version bump & editable packaging hygiene, doc alignment, pre-release verification gate. Hybrid ML-KEM-768 (`mode=1`) is reserved and rejected pre-KDF for a future post-`v1.0` track (zero `liboqs`/CMake dependency).
* **Sprint 5 (`v1.1-alpha`) — Client-Side TS Engine & Interop:** Complete — `tests/vectors/v1_interop.json` golden vectors, standalone `web/` (Vite + TypeScript + Vitest), Web Crypto + single-threaded WASM Argon2id Web Worker, full 7-carrier port with byte-for-byte Python `v1.0.0` compatibility.
* **Sprint 6 (`v1.1.0`) — Static Dispatch Desk & Firebase Handoff:** Complete — zero-knowledge static *Bureaucratic Nocturne* UI wired to `SebaldWorkerClient`, `firebase.json` with strict CSP/security headers, `docs/HOSTING_HANDOFF.md` for `whalegames.net` (Secure Data Research), static/bundle/`firebase.json` audit tests.
* **Sprint 7 (`v1.2-alpha.1`) — Steganalysis Harness & `lexicon_v2` Foundation:** Complete — automated offline steganalysis harness (`tests/steganalysis/`, `scripts/run_steganalysis_benchmark.py`) covering F1–F5 & F7, synthetic frozen `0x20` regression vector (`tests/steganalysis/fixtures/frozen_v0x20_dispatch.json`), committed `v0x20_baseline.json`, and curated 2,048-word countable singular-noun lexicon (`src/sebald_core/data/lexicon_v2_nouns.txt`, SHA-256 verified via `load_lexicon_v2()`).
* **Sprint 8 (`v1.2-alpha.2`) — `0x21` Grammatical Cover Engine:** Complete — single singular-noun lexicon + length-indexed bridge grammars across carriers `0x00`–`0x05`; `0xFE` Custom Cover stays on `0x20` positional weaving with explicit CLI/UI disclosure; full 1,000-dispatch/carrier/tier comparison (`v0x21_report.json`, `24,000` dispatches) against `v0x20_baseline.json`.
* **Sprint 9 (`v1.2-beta`) — TypeScript `0x21` Engine & Bidirectional Interop:** Complete — single-source lexicon Vite plugin for `lexicon_v1.txt` + `lexicon_v2_nouns.txt` (constant-time XOR SHA-256 checks); deterministic `0x20` + `0x21` interop vectors; full `0x21` codec and all 6 bridge grammars ported to `web/src/` with `grammar_parity.test.ts` and bidirectional interop.
* **Sprint 10 (`v1.2.0`) — Passphrase Guardrails, Threat Model & Release:** Complete — zero-dependency shared offline passphrase strength estimator (Python + TypeScript + `app.js` parity); CLI warning + `--allow-weak-passphrase` flag; Web UI live local-only strength meter & explicit confirmation toggle (`WEAK_PASSPHRASE`); candid T0–T2 threat model and before/after steganalysis report in `README.md`, `docs/PROJECT_OVERVIEW.md`, and `docs/HOSTING_HANDOFF.md`; bumped Python and web to `1.2.0` and tagged `v1.2.0` (`168` Python + `37` Web Vitest tests) for Secure Data Research deployment (`whalegames.net`).

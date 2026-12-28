# **Sebald 2.0 — Project Overview & Technical Blueprint**

| Field | Specification |
| :---- | :---- |
| **Codename** | Sebald 2.0 |
| **Internal Monogram** | V.F.D. (intentionally unexpanded) |
| **Document Version** | v1.2.0 (Python CLI/Local Web & Static Client-Side Web) |
| **Date** | December 27, 2026 |
| **Target Environment** | System76 Pangolin — Ubuntu 24.04 LTS (Python 3.12+) |
| **Execution Model** | Orchestration Agent (spec, plan review, sprint audit) \-\> Local Antigravity Agent (implementation) |
| **Status** | v1.2.0 Complete (Sprints 1–10) |

# **1\. Executive Overview & Mission**

Sebald 2.0 is a local-first Python encoder/decoder and interactive web utility that modernizes classic fixed-stride null-cipher steganography for an era concerned with both classical scanning and post-quantum resilience. Classic fixed-stride steganography relies entirely on security through obscurity: once an observer checks regular word intervals after an obvious cue, plaintext words spill out immediately and create detectable linguistic awkwardness.

Sebald 2.0 keeps the tactile, dryly theatrical charm of hiding dispatches inside curiously mismatched mid-century prose while separating confidentiality from obscurity. Every message is encrypted first using vetted symmetric authenticated encryption and a memory-hard key derivation function, then embedded across a per-message permuted 2,048-word lexicon using keyed variable strides inside selectable archival media formats.

**Primary user goals:**

* A concise, auditable Python encoder/decoder and CLI operating on UTF-8 plaintext up to a practical dispatch limit (256 bytes, bucket-padded).  
* A local interactive web interface for encoding, selecting media carriers, inspecting byte budgets and stride telemetry, exporting dispatches, and decoding pasted or uploaded Sebald text.  
* Multiple curated media-format carriers (plus Custom Cover mode) that wrap encoded dispatches in cohesive, copy-paste-safe mid-century documents.

# **2\. Aesthetic & Editorial Charter ("Bureaucratic Nocturne")**

* **Visual Identity:** Mid-century observatory and archival dispatch desk. Use the monogram V.F.D. without ever expanding it in UI copy or documentation.  
* **Dual Switchable Themes:**  
  * **Gaslight Room (Dark):** Deep slate-charcoal background, muted brass/ochre accents, fine hairline rules, quiet contrast.  
  * **Archival Folio (Light):** Warm unbleached parchment background, iron-gall ink typography, restrained vermilion wax-seal status accents.  
* **Typography & Stamps:** Local/system serif fonts for generated cover documents paired with crisp monospace for telemetry, byte budgets, and dry administrative stamps (FILED, DISPATCH SEALED, VERIFICATION FAILED, BUDGET EXCEEDED).  
* **Voice & Tone:** Polite, formally understated, slightly ominous mid-century correspondence—dry humor through bureaucratic precision rather than winking jokes.  
* **Strict Negative Constraint:** Zero references, quotes, character names, titles, plots, or slogans from any fictional children's book series or television adaptation.

# **3\. Project Scope & Explicit Non-Goals**

## **Scope Matrix**

| Component | Scope Status | Summary Description |
| :---- | :---- | :---- |
| **Core Library (`sebald_core`)** | Complete (Sprint 1) | Binary envelope, Argon2id \+ HKDF-SHA256 \+ AES-256-GCM, 2,048-word lexicon, Fisher-Yates permutation, keyed variable stride, canonical tokenizer. |
| **Command-Line Tool (`sebald_cli`)** | Complete (Sprints 1–2, 4) | Subcommands for `encode`, `decode`, `capacity`, and `formats`; passphrase read via getpass, stdin, or fd; `--format` selector; `--body-only` stealth export. |
| **Media-Format Carriers (`sebald_carriers`)** | Complete (Sprint 2) | Pluggable format interface, 5 curated archival text generators, and Custom Cover mode with word-budget validation. |
| **Local Web App (`sebald_web`)** | Complete (Sprints 3–4) | FastAPI loopback-only server (`127.0.0.1`), offline-only assets, single-page V.F.D. Dispatch Desk UI, Copy Body Only stealth action, `.txt`/`.md`/`.html` export, `scripts/run_local.sh` launcher. |
| **Static Client-Side Web App (`web/`, `v1.1`)** | Complete (Sprints 5–6) | Standalone 100% client-side Vite + TypeScript + WASM Argon2id (Web Worker) Dispatch Desk UI for zero-knowledge Firebase Hosting on `whalegames.net`; byte-for-byte interop with Python `v1.0.0`. |
| **Hybrid PQC Mode (`sebald_pqc`)** | Deferred (Post-v1.0; `mode=1` reserved) | Optional ML-KEM-768 key encapsulation track deferred past `v1.0.0`; `mode=1` remains reserved and rejected pre-KDF with zero `liboqs`/CMake dependency. |
| **Statistical Undetectability** | Out of Scope | Classic word-injection steganography produces measurable perplexity anomalies; LLM token-steering stego is a separate research track. |
| **Large-File Embedding** | Out of Scope | Plaintext capped at 256 UTF-8 bytes so text carriers stay readable and copy-pasteable (unless a binary carrier is explicitly approved for Sprint 4). |
| **Cloud / Multi-User Hosting** | Out of Scope (Backend / Accounts) | No hosted backend, user accounts, telemetry, or remote API calls; `v1.1` uses strictly static client-side Firebase Hosting with zero network calls after load. |

# **4\. Threat Model & Non-Negotiable Cryptographic Invariants**

## **4.1 Threat Model (T0–T2) & Steganalysis Comparison (`0x20` vs. `0x21`)**

| Tier | Adversary Profile | Outcome (`0x21` Built-In Carriers `0x00`–`0x05`) | Notes & Limits |
| :---- | :---- | :---- | :---- |
| **T0** | Casual human reader | **Passes** | Grammatical singular-noun cover (`lexicon_v2_nouns.txt`) and length-indexed bridge grammars read as dry mid-century archival prose. |
| **T1** | Blind statistical analyst (no repo) | **Passes** | Blind F1 membership drops from `0.9966` to `0.0000`, excess 5-gram repetition drops to `0.0000`, comma offset `5–8` drops from `1.0000` to `0.3247`, token-5 gap drops to `0.0000`. |
| **T2** | Kerckhoffs analyst (public repo) | **Confidentiality holds** | `Argon2id` + `HKDF-SHA256` + `AES-256-GCM` protects confidentiality. Fixed-cadence public preamble (`5, 11, ..., 83`) intentionally exposes `version`, `carrier_id`, and `bucket_id` to prevent passphrase-derived salt-oracle attacks (Invariant 7). Scaffold-only F1 upper bound: `0.7139`. |

| Detector / Signal | Before (`0x20`, `1,200` dispatches) | After (`0x21`, `24,000` dispatches) | Outcome |
| :---- | :---- | :---- | :---- |
| **F1 Lexicon Membership F1 (blind)** | `0.9966` (`0.9951–0.9983`) | **`0.0000`** | Eliminated |
| **F1 Scaffold-Only F1 (Kerckhoffs)** | — | `0.7139` (`0.7075–0.7199`) | Noun-slot base rate bound |
| **F2 Grammar Violation Rate (mean)** | `0.0416` (`0.0295–0.0532`) | **`0.0058`** (`0.0055–0.0065`) | **−86%** |
| **F2 Determiner Chain/Orphan** | `13,631` total | **`0`** total | Eliminated |
| **F2 Function-Word Overwrites** | `6,954` total | **`0`** total | Eliminated |
| **F3 Excess 5-Gram Repetition (mean)** | `0.0523` (`0.0206–0.0910`) | **`0.0000`** | Eliminated |
| **F3 Max 5-Gram Repetition** | `9` | **`1`** | Eliminated |
| **F4 Comma Offset 5–8 Fraction** | `1.0000` | **`0.3247`** (`0.3024–0.3494`) | Fixed cadence broken |
| **F4 Comma Offset Entropy (bits)** | `1.9345` | **`3.7304`** | **+1.80 bits** |
| **F4 Period at Clause Boundary** | `0.0502` | **`1.0000`** | Natural sentence closure |
| **F5 Token-5 Exposure Gap** | `1.0000` | **`0.0000`** | Eliminated (global) |
| **F5 Opening 5-Gram Entropy (bits)** | `2.2539` | **`9.9222`** | **+7.67 bits** |
| **F5 Unique Opening 5-Grams/cell** | `5` | **`970–991`** (of `1,000`) | Near-unique openings |

* **Custom Cover Mode (`0xFE`):** Preserves user-supplied prose via wire version `0x20` positional weaving over `lexicon_v1.txt` rather than `0x21` grammatical blending.
* **WS6 Passphrase Strength Guardrails:** Zero-dependency shared offline estimator (Python + TypeScript + `app.js` parity) enforced strictly on Encode paths (`--allow-weak-passphrase` in CLI; confirmation checkbox / `allow_weak_passphrase: true` in Web UI & API; dedicated `"WEAK_PASSPHRASE"` code). Decode paths never block weak passphrases.

## **4.1b What Sebald 2.0 Protects Against**

* **Casual & Passive Inspection:** Messages appear as stylized archival prose with no plaintext leakage.  
* **Fixed-Stride & Cue Scanning:** Keyed variable hops in \[3, 9\] and per-message lexicon permutation defeat fixed-interval word extraction scripts.  
* **Salt-Oracle Bypass:** The random salt lives in a fixed-cadence public preamble, so attackers cannot test passphrase guesses against lexicon positions without executing Argon2id.  
* **Tampering & Partial-Edit Attacks:** Full preamble \+ bucket metadata are authenticated as AES-256-GCM Associated Data (AAD); modified headers, dropped words, or altered payloads fail verification uniformly.  
* **Quantum Grover Margin on Symmetric Layer:** 256-bit keys across AES-256-GCM, HKDF-SHA256, and HMAC-SHA256 preserve strong symmetric resistance against Grover's algorithm speedup. (Shor's algorithm does not apply to symmetric-only mode.)

## **4.2 What Sebald 2.0 Does NOT Claim to Protect Against**

* **Active Statistical / ML Steganalysis:** Automated perplexity or language-model detectors can generally flag injected vocabulary as unnatural prose. Sebald 2.0 provides cryptographic confidentiality plus charming obfuscation—not nation-state covert deniability.  
* **Exact-Length Side Channels Inside Unpadded Ranges:** Bucket padding hides exact length inside 32B / 64B / 128B / 256B tiers, not which tier was selected.  
* **Compromised Endpoints or Weak Passphrases:** Keyloggers, swapped clipboard tools, or short dictionary passphrases undermine any local encryption scheme.  
* **Compression Oracles (If Added Later):** Optional zlib compression before bucketing would remain off by default due to compression-length side-channel concerns.

## **4.3 Non-Negotiable Cryptographic Invariants**

1. **No Custom Primitives:** Use vetted implementations from pyca/cryptography (AESGCM, Argon2id, HKDF). Confirm Argon2id availability and pin exact versions during Sprint 1 setup.  
2. **Pre-KDF Parameter Validation:** Validate kdf\_profile and bounds against an explicit allowlist BEFORE invoking Argon2id to prevent memory/CPU denial-of-service from crafted inputs.  
3. **Fresh Per-Message Randomness:** Generate os.urandom(16) salt and os.urandom(12) nonce on every encode call. Never reuse nonces.  
4. **Authenticated Preamble (AAD):** Pass the complete 19-byte binary preamble (version, header\_flags, carrier\_id, salt) as AES-256-GCM Associated Data.  
5. **Unified Verification Failure:** Wrong passphrase, tampered preamble, invalid pad bits, truncated slot counts, and tampered ciphertext all raise one unified SebaldVerificationError without leaking which check failed.  
6. **Zero Secret Persistence or Logging:** Never log, print, write to URL params, or store passphrases/plaintexts in exception messages, HTTP access logs, or browser localStorage/sessionStorage.  
7. **Passphrase-Independent Preamble Slots:** Never derive preamble/salt word locations from the raw passphrase.

# **5\. System Architecture & Target Environment**

## **5.1 Ubuntu 24.04 LTS Environment Rules**

* Ubuntu 24.04 ships with Python 3.12 as python3 (no default unversioned python command) and enforces PEP 668 against global pip installs.  
* Always initialize and use a local virtual environment: python3 \-m venv .venv (install python3-venv via apt if absent). Use .venv/bin/python and .venv/bin/pytest directly.  
* Bind FastAPI/Uvicorn strictly to 127.0.0.1 (never 0.0.0.0).  
* Zero external CDNs, remote Google Fonts, analytics, or external runtime fetches. Web UI operates fully offline.

## **5.2 Repository Layout (`v1.0.0`)**

```
Sebald/
  AGENTS.md                  # Workspace invariants for Antigravity
  pyproject.toml             # Python >=3.12, pinned dependencies (v1.0.0)
  README.md                  # Operational manual and threat-model notes
  docs/
    PROJECT_OVERVIEW.md      # Technical blueprint & release record
    HOSTING_HANDOFF.md       # Firebase Hosting deployment & UAT runbook (whalegames.net)
  firebase.json              # Root Firebase Hosting config (strict CSP & security headers)
  scripts/
    run_local.sh             # Loopback-only 127.0.0.1 web launcher via .venv
  src/
    sebald_core/
      __init__.py
      errors.py              # SebaldVerificationError, BudgetError, ConfigError
      crypto.py              # Binary envelope, Argon2id, HKDF-SHA256, AES-256-GCM
      lexicon.py             # Versioned 2,048-word ASCII lexicon + permutation
      stego.py               # 11-bit packing, preamble cadence, keyed variable stride
      tokenize.py            # Canonical copy-paste-safe normalizer/tokenizer
      filler.py              # Neutral archival prose corpus (0x00)
      data/
        lexicon_v1.txt       # Bundled offline 2,048-word ASCII lexicon
    sebald_carriers/
      __init__.py
      base.py                # Carrier protocol & shared word-slot weaving logic
      correspondence.py      # 0x01 Archival Correspondence
      field_log.py           # 0x02 Naturalist Field Log
      playbill.py            # 0x03 Theatrical Playbill / Critique
      culinary.py            # 0x04 Culinary Notice / Recipe Card
      manifest.py            # 0x05 Inventory Manifest / Errata Slip
      custom.py              # 0xFE User-supplied Custom Cover validator/weaver
    sebald_cli/
      __init__.py
      main.py                # argparse CLI: encode (--body-only), decode, capacity, formats
    sebald_web/
      __init__.py
      __main__.py            # python -m sebald_web entry point
      app.py                 # FastAPI server + REST API endpoints (127.0.0.1 only)
      static/                # Local CSS custom properties, vanilla ES module (app.js)
      templates/             # Single-page V.F.D. Dispatch Desk UI (index.html)
  tests/
    conftest.py
    test_carriers.py
    test_cli.py
    test_crypto.py
    test_lexicon.py
    test_stego.py
    test_tokenize.py
    test_web_api.py
```

# **6\. Cryptographic Envelope & Steganographic Codec Specification**

## **6.1 Binary Preamble (19 Bytes \= 152 Bits \-\> 14 Slots at 11 Bits/Slot)**

| Field | Size | Value / Encoding | Notes |
| :---- | :---- | :---- | :---- |
| **version** | 1 byte | `0x20` | Protocol version identifier (Sebald 2.0) |
| **header\_flags** | 1 byte | Bit-packed: mode (1 bit), kdf\_profile (3 bits), reserved (2 bits, must be 0), bucket\_id (2 bits) | bucket\_id: 00=32B, 01=64B, 10=128B, 11=256B; mode: 0=passphrase symmetric, 1=hybrid PQC |
| **carrier\_id** | 1 byte | `0x00`–`0x05`, `0xFE` | Metadata identifying format class (authenticated in AAD) |
| **salt** | 16 bytes | `os.urandom(16)` | Fresh public CSPRNG salt per message |
| **Trailing pack bits** | 2 bits | `00` | 14 slots x 11 bits \= 154 bits (152 data \+ 2 zero pad bits checked on decode) |

## **6.2 Key Derivation & Domain Separation**

* **Profile 0 (Default Baseline):** Argon2id following RFC 9106 memory-constrained parameters: iterations \= 3, memory\_cost \= 65536 KiB (64 MiB), lanes \= 4, output length \= 32 bytes.  
* **Test Profile Handling:** Fast unit-test parameters may only be injected through explicit test fixtures/mocking—never exposed as a production default or accepted in production header profiles.  
* **HKDF-SHA256 Key Expansion:** Expand the 32-byte Argon2id root key using distinct info labels into three 32-byte subkeys:  
  * **enc\_key** (`info: b"sebald-2.0/enc-key"`) \-\> AES-256-GCM encryption/decryption  
  * **stride\_key** (`info: b"sebald-2.0/stride-key"`) \-\> `HMAC-SHA256(stride_key, uint32_be(slot_index))` sampling hop distance uniformly in \[3, 9\] (mean stride \= 6\) via rejection sampling to avoid modulo bias  
  * **lex\_perm\_key** (`info: b"sebald-2.0/lex-perm-key"`) \-\> deterministic Fisher-Yates permutation of the 2,048-word lexicon using HMAC-SHA256 stream bytes

## **6.3 Inner Payload Framing & AES-256-GCM**

* **Inner Plaintext:** `uint16_be(byte_length)` \+ UTF-8 plaintext bytes (`0 <= byte_length <= 256`) \+ zero-padding bytes up to chosen bucket size B (32, 64, 128, or 256 bytes). Auto-select smallest fitting bucket unless user overrides to a larger tier.  
* **Ciphertext Wire Frame:** nonce (12 bytes, `os.urandom(12)`) \+ AES-256-GCM ciphertext (2 \+ B bytes) \+ auth tag (16 bytes) \= B \+ 30 bytes total.  
* **Associated Data (AAD):** Exact 19-byte preamble.

## **6.4 Lexicon Design & Capacity Math (11 Bits per Slot \= 2,048 Words)**

* **Wordlist Rules:** Versioned, deterministic, offline 2,048-word list; strictly unique lowercase ASCII matching `^[a-z]+$`; no contractions, apostrophes, hyphens, accents, or proper nouns; ordinary neutral English vocabulary suitable for archival prose. Store SHA-256 checksum of canonical wordlist to guarantee cross-platform stability.  
* **Preamble Placement:** Placed at a fixed opening cadence (proposed default: stride 6, matching mean payload stride; alternative option stride 4 noted in Open Decisions) beginning immediately after a subtle, non-gimmicky opening context—no fixed "bell" or "ring" trigger words required.  
* **Payload Placement:** Begins immediately after the final preamble slot using keyed variable hops in \[3, 9\] (mean \= 6).

### **Capacity & Cover Prose Budget (11-bit Lexicon, Preamble Cadence 6, Payload Stride \[3, 9\])**

| Tier | Max Plaintext | Payload Bytes (B+30) | Payload Slots (pad bits) | Total Slots (14 preamble \+ payload) | Est. Mean Words (\~6/slot) | Worst-Case Words (14x6 \+ payloadx9) |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Micro** | 32 B | 62 B (496 bits) | 46 (10 pad bits) | 60 slots | \~360 words | 498 words |
| **Standard** | 64 B | 94 B (752 bits) | 69 (7 pad bits) | 83 slots | \~498 words | 705 words |
| **Extended** | 128 B | 158 B (1,264 bits) | 115 (1 pad bit) | 129 slots | \~774 words | 1,119 words |
| **Maximum** | 256 B | 286 B (2,288 bits) | 208 (0 pad bits) | 222 slots | \~1,332 words | 1,956 words |

## **6.5 Canonical Copy-Paste Tokenizer Rules**

To survive copying and pasting through chat apps, email clients, rich-text editors, and line wraps:

* Apply Unicode NFKC normalization and convert smart quotes/dashes to ASCII equivalents.  
* Replace line breaks, tabs, and Unicode whitespace with single spaces.  
* Strip leading/trailing punctuation around whitespace-delimited tokens and lowercase to ASCII.  
* Handle hyphenated words and contractions deterministically (documented single rule shared identically by encoder and decoder; filler generator avoids ambiguous tokens around codeword slots).  
* Include explicit fuzz tests covering CRLF vs LF, double spaces, smart quotes, em-dashes, uppercase titles, and trailing commas/periods on codeword slots.

# **7\. Media-Format Carrier Specification (sebald\_carriers)**

Each carrier implements a common adapter protocol exposing format metadata (carrier\_id, name, description, aesthetic tags), chrome/formatting rules, prose generation that weaves exact codeword tokens at required slot positions, and clean round-trip compatibility with the single canonical tokenizer.

## **Planned Media Formats**

| Carrier ID | Format Name | Persona / Structure | Typical Dispatch Feel |
| :---- | :---- | :---- | :---- |
| 0x00 | Neutral Archival Prose | Plain structured paragraphs (Sprint 1 default) | Baseline engine verification corpus |
| 0x01 | Archival Correspondence | Salutation, filing reference line, formal paragraphs, sign-off | Typed mid-century office memorandum or letter |
| 0x02 | Naturalist Field Log | Dated entries, barometric/weather notes, botanical/avian sightings | Observatory or expedition field notebook |
| 0x03 | Theatrical Playbill / Critique | Opening-night column, cast credits, intermission notices | Dry, slightly unimpressed arts review |
| 0x04 | Culinary Notice / Recipe Card | Preparation cautions, pantry quantities, cellar recommendations | Oddly formal household instruction sheet |
| 0x05 | Inventory Manifest / Errata Slip | Numbered crate descriptions, archival corrections, dock notes | Warehouse audit or catalog addendum |
| 0xFE | Custom Cover Mode | User-supplied cover text; checks word budget before weaving slots | Bring-your-own innocent draft |

Important Design Check for Sprint 2: Metadata chrome (titles, filing numbers, dates, dividers) must either use strictly non-tokenizable framing or explicitly define a single clean body marker so headers and footers never shift slot indices during copy-paste.

# **8\. Local Interactive Web Application (`sebald_web`)**

## **8.1 Local REST API Endpoints (127.0.0.1 Only)**

* `GET /api/health` — Liveness check returning version only.  
* `GET /api/formats` — List of registered carriers, IDs, descriptions, and sample snippet metadata.  
* `GET /api/capacity` — JSON bucket capacity table (bytes, slots, mean/worst-case word counts).  
* `POST /api/encode` — Accepts plaintext, passphrase, carrier\_id, optional bucket override, optional custom cover text; returns formatted dispatch, metadata telemetry (bucket tier, slot count, word count), and optional local-only slot index map for the Encode preview highlighter.  
* `POST /api/decode` — Accepts Sebald text and passphrase; returns decoded plaintext \+ verified metadata (carrier\_id, bucket tier) or HTTP 400/422 with a single generic verification error message (no stack traces, no oracle).

## **8.2 Dispatch Desk UI Features**

* Two primary views: Encode Dispatch and Decode Dispatch.  
* Media-format selector cards with dry V.F.D. descriptions and sample styling previews.  
* Live UTF-8 byte counter and bucket-tier meter (Micro / Standard / Extended / Maximum) with clear over-budget handling (\>256B).  
* Theme switch: Gaslight Room (dark) vs. Archival Folio (light).  
* Export actions: Copy to Clipboard, **Copy Body Only** (strips `V.F.D.` chrome and boundary markers for framed carriers `0x01`–`0x05`), Download `.txt`, Download `.md`, Download printable `.html` folio card.  
* Local-Only "Reveal Cadence" toggle on the Encode result preview (highlights preamble vs. payload slots visually; strictly client-side and never included in exported text).  
* Security UX: Password field `autocomplete="off"`, cleared on explicit Wipe Desk button or tab switch; zero localStorage/sessionStorage usage for secrets or messages.

# **9\. Hybrid Post-Quantum Extension (Deferred Post-v1.0 — ML-KEM-768)**

> **Confirmed `v1.0.0` Decision:** Optional `[pqc]` (ML-KEM-768) is deferred past `v1.0.0`. `mode=1` remains reserved in the binary preamble and is rejected pre-KDF. No `liboqs`, `liboqs-python`, or CMake dependencies are included in `v1.0.0`, preserving compact, human-readable field notes alongside full 256-bit symmetric Grover resistance (`Argon2id` + `HKDF-SHA256` + `AES-256-GCM`).

* **Future Packaging:** If revived in a post-v1.0 release, isolate behind an optional extra (`pip install -e ".[pqc]"`) using `liboqs-python` wrapping native `liboqs`.  
* **Future Mode Design:** Pair FIPS 203 ML-KEM-768 key encapsulation (public key 1,184 bytes; secret key 2,400 bytes; ciphertext 1,088 bytes; shared secret 32 bytes) with HKDF-SHA256 \+ AES-256-GCM so two peers with exchanged public keys can transmit without sharing a passphrase.  
* **Candid Size Trade-Off:** Embedding a 1,088-byte ML-KEM-768 ciphertext at 11 bits/slot requires 792 extra codeword slots (`ceil(8704 / 11) = 792`). At mean stride 6, that adds roughly 4,752 cover words—turning a single dispatch into a \~5,000–6,000-word monograph. Any post-v1.0 PQC design must explicitly choose among:  
  * **Option A:** Extended archival ledger/monograph text carrier.  
  * **Option B:** Optional binary carrier (e.g., PNG LSB stego) suited for ML-KEM-768 envelopes.  
  * **Option C:** Out-of-band KEM ciphertext header paired with Sebald-encoded payload.

# **10\. Development Roadmap & Gate Criteria (v1.0 & v1.1)**

## **Development Roadmap**

| Sprint | Focus | Key Deliverables | Exit Gate Criteria |
| :---- | :---- | :---- | :---- |
| **Sprint 1** | Core Crypto & CLI | Repo scaffold, pyproject.toml, .venv, sebald\_core (envelope, Argon2id/HKDF/AES-GCM, 2,048-word lexicon, keyed stride, tokenizer, neutral filler), sebald\_cli (encode/decode/capacity), pytest suite | All 4 buckets round-trip; \>256B rejected cleanly; invalid KDF profile rejected before Argon2id; preamble/ciphertext/wrong-key failures all raise identical SebaldVerificationError; copy-paste fuzz tests pass; repeated encodes differ. |
| **Sprint 2** | Media-Format Carriers | sebald\_carriers plugin protocol, 5 curated V.F.D. archival formats, Custom Cover validator/weaver, CLI \--format flag, header/body boundary rule | Every format \+ Custom Cover passes encode \-\> normalize \-\> decode round-trip tests; prose tone adheres strictly to negative constraint; word-budget shortfalls return actionable errors. |
| **Sprint 3** | Local Web App | FastAPI loopback server (127.0.0.1), REST endpoints, offline-only single-page Dispatch Desk UI, dual themes, Reveal Cadence toggle, Copy \+ .txt/.md/.html downloads | Zero external network requests verified; desktop \+ mobile responsive; graceful inline errors with zero secret leakage in logs/HTTP responses; no passphrase persistence. |
| **Sprint 4** | Hardening, Stealth Export & Packaging (`v1.0.0`) | CLI `--body-only` flag, Web UI **Copy Body Only** control, executable `./scripts/run_local.sh` loopback launcher, version bump to `1.0.0`, editable packaging hygiene, documentation alignment, pre-release verification checklist (ML-KEM-768 `mode=1` deferred post-v1.0) | Core installs/runs cleanly with zero `liboqs`/CMake deps; stealth body-only outputs round-trip cleanly without chrome/markers; launcher enforces `127.0.0.1`; docs match code behavior accurately. |
| **Sprint 5 (`v1.1-alpha`)** | Client-Side TS Engine & Interop | Complete — Export deterministic Python `v1.0.0` golden vectors (`tests/vectors/v1_interop.json`); scaffold `web/` (Vite + TypeScript + Vitest); implement Web Crypto (`AES-256-GCM`, `HKDF-SHA256`, `HMAC-SHA256`) + single-threaded WASM Argon2id in a Web Worker; port SHA-256-verified lexicon, tokenizer, stego codec, and all 7 carriers | 100% pass rate on Python `v1.0.0` <-> TypeScript interop vectors across all 4 buckets and all 7 carriers; zero `SharedArrayBuffer`/COOP/COEP dependency; pre-KDF allowlist and unified `Verification failed.` parity verified. |
| **Sprint 6 (`v1.1.0`)** | Static Dispatch Desk & Firebase Handoff | Complete — Connect Bureaucratic Nocturne UI (*Gaslight Room* & *Archival Folio* themes, Reveal Cadence, Copy Body Only, `.txt`/`.md`/`.html` exports) to the Web Worker engine; add `firebase.json` with strict CSP (`'wasm-unsafe-eval'`, `default-src 'self'`) and security headers; author `docs/HOSTING_HANDOFF.md` for Secure Data Research (`whalegames.net`) | Production `vite build` + preview verified with zero outbound network requests during encode/decode; zero secret persistence in `localStorage`/`sessionStorage`; Firebase Hosting config and handoff docs validated; negative-constraint audit clean. |
| **Sprint 7 (`v1.2-alpha.1`)** | Steganalysis Harness & `lexicon_v2` Foundation | Complete — Automated offline steganalysis harness (`tests/steganalysis/`, `scripts/run_steganalysis_benchmark.py`) covering F1–F5 & F7; synthetic frozen `0x20` regression vector; committed `v0x20_baseline.json` (1,200 dispatches); curated 2,048-word countable singular-noun `lexicon_v2_nouns.txt` + `LEXICON_V2_SHA256` + `load_lexicon_v2()` | Zero breaking changes to `0x20` or `web/`; frozen vector decodes via unmodified `decode_dispatch()` and reproduces F1 baseline; all Python + Web tests pass; negative-constraint audit clean. |
| **Sprint 8 (`v1.2-alpha.2`)** | `0x21` Grammatical Cover Engine | Complete — Implemented `0x21` grammatical cover engine using `lexicon_v2_nouns.txt` and length-indexed bridge grammars for carriers `0x00`–`0x05`; kept `0xFE` Custom Cover on `0x20` positional weaving with explicit CLI/UI disclosure | Full 1,000-dispatch/carrier/tier steganalysis comparison (`v0x21_report.json`, 24,000 dispatches) against `v0x20_baseline.json`; backward-compatible `0x20` decode preserved; negative-constraint audit clean. |
| **Sprint 9 (`v1.2-beta`)** | TypeScript `0x21` Engine & Bidirectional Interop | Complete — Extended Vite single-source lexicon plugin for `lexicon_v1.txt` + `lexicon_v2_nouns.txt` (constant-time XOR SHA-256 checks); extended `scripts/export_interop_vectors.py` for deterministic `0x20` + `0x21` vectors; ported `0x21` codec and all 6 bridge grammars to `web/src/` | 100% pass rate on Python ↔ TypeScript `0x20` + `0x21` interop vectors and `grammar_parity.test.ts`; zero new external runtime dependencies; static offline parity preserved. |
| **Sprint 10 (`v1.2.0`)** | Passphrase Guardrails, Threat Model & Release | Complete — Zero-dependency shared offline passphrase strength estimator (Python + TS + `app.js` parity); CLI warning + `--allow-weak-passphrase` flag; Web UI live local-only strength meter & explicit confirmation toggle (`WEAK_PASSPHRASE`); updated T0–T2 threat model and before/after steganalysis report in `README.md`, `docs/PROJECT_OVERVIEW.md`, and `docs/HOSTING_HANDOFF.md`; bumped Python and web to `1.2.0` | All Python, Web, interop, parity, CSP live-preview, and negative-constraint gates green; ready to tag `v1.2.0` for Secure Data Research deployment (`whalegames.net`). |

# **11\. Orchestration Workflow & AGENTS.md Governance**

## **11.1 Sprint Loop**

1. Orchestrator issues a scoped `/plan` prompt for the sprint.  
2. Local Antigravity agent inspects the repo and generates an Implementation Plan artifact—without modifying code yet.  
3. User brings the plan back to the Orchestrator for cryptographic, architectural, and scope review.  
4. After revisions (if any), user approves execution in Antigravity.  
5. Orchestrator audits completed diffs, test output, and edge cases at the sprint gate before authorizing the next sprint.

## **11.2 Canonical AGENTS.md Summary (Save at Repo Root)**

```
Project Identity: Sebald 2.0, local-first Python 3.12+ keyed steganographic encoder/decoder; dry mid-century archival aesthetic with unexpanded V.F.D. monogram; zero references to any fictional book/TV series.

Environment: Ubuntu 24.04 LTS, .venv/bin/python and .venv/bin/pytest only, bind strictly to 127.0.0.1, zero external CDNs/fonts/analytics.

Cryptographic Invariants: Vetted pyca/cryptography primitives; pre-Argon2id parameter allowlist; fresh random 16B salt and 12B nonce; full 19B preamble as AAD; unified SebaldVerificationError; zero secret logging/persistence; passphrase-independent preamble slots.

Workflow: Always generate an implementation plan artifact before editing code on a new sprint; typed modules + pytest adversarial coverage.
```

# **12\. Finalized Design Decisions (v1.0.0 & v1.1.0)**

* **Preamble Cadence:** Fixed stride `6` (blends cleanly with mean payload stride `6`; 360–1,332 mean words).  
* **ML-KEM-768 (`mode=1`):** Deferred past `v1.0.0`; `mode=1` stays reserved and rejected pre-KDF to keep field notes compact and avoid `liboqs`/CMake dependencies.  
* **Compression Flag:** Kept disabled in `v1.0.0` to avoid compression-length side channels.  
* **Stealth Body-Only Export:** Supported in both CLI (`--body-only`) and Web UI (**Copy Body Only**, client-side marker stripping for framed carriers `0x01`–`0x05`).  
* **`v1.1` Static Client-Side Web App (`whalegames.net`):** Standalone Vite + TypeScript + single-threaded WASM Argon2id (Web Worker) port for zero-knowledge Firebase Hosting under Secure Data Research (`whalegames.net`), maintaining byte-for-byte interop with Python `v1.0.0` and zero network calls after load.
* **`v1.2.0` (`0x21`) Planned Architecture:** Single 2,048-word countable singular-noun lexicon (`lexicon_v2_nouns.txt`) paired with length-indexed bridge grammars for carriers `0x00`–`0x05`; `0xFE` Custom Cover remains on `0x20` positional weaving with explicit disclosure; zero-dependency shared offline passphrase strength estimator (Python + TS); full `v1.2.0` release tagged and signaled to Sam for `whalegames.net` deployment.

# **13\. Verification Checklist (Pre-Release Gate)**

* Clean Ubuntu 24.04 .venv install reproduces without system pip changes.  
* All 2,048 lexicon words verified unique, lowercase ASCII `[a-z]+`, checksum recorded.  
* Unit \+ fuzz suite passes: multibyte UTF-8, empty/1B/32B/64B/128B/256B, smart quotes, CRLF, case shifts, punctuation wrapping, bit-flips, truncation, invalid KDF profile rejection.  
* Web app verified binding strictly to 127.0.0.1 with zero outbound network requests.  
* Manual audit confirms zero fictional source-material references anywhere in source code, lexicon, carrier templates, UI text, or docs.


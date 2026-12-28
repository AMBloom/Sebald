# Sebald 2.0 (`v1.2.0`) — Firebase Hosting Handoff Runbook

**Recipient:** Sam, Secure Data Research (`whalegames.net`)  
**Release Artifact:** Static client-side Dispatch Desk (`web/dist/`)  
**Hosting Config:** `firebase.json` (repository root)

---

## 1. Architecture Summary (Zero-Knowledge Static Hosting)

Sebald 2.0 `v1.2.0` runs **100% client-side** in the user's browser with zero backend API, database, accounts, telemetry, or analytics:

- **Dual Wire Support (`0x21` + `0x20`):** Built-in carriers (`0x00`–`0x05`) encode with wire version `0x21` grammatical singular-noun cover (`lexicon_v2_nouns.txt`). Custom Cover Mode (`0xFE`) preserves user-supplied prose via wire version `0x20` positional weaving (`lexicon_v1.txt`). Both `0x20` and `0x21` dispatches decode seamlessly.
- **Offline Passphrase Guardrails (WS6):** Zero-dependency client-side strength estimator (parity-verified against Python and local FastAPI UI) displays a live meter beneath the Encode passphrase field and requires explicit checkbox acknowledgement before sealing weak passphrases. Decode is **never** blocked by passphrase strength.
- **Cryptography:** Web Crypto API (`AES-256-GCM`, `HKDF-SHA256`, `HMAC-SHA256`) + single-threaded WASM `Argon2id` (Profile 0: `iterations=3`, `memory=65536 KiB`, `lanes=4`, `length=32`) via `hash-wasm` (`4.13.0`).
- **Off-Main-Thread Execution:** All key derivation, lexicon permutation, and encoding/decoding run inside a dedicated ES module Web Worker (`web/dist/assets/sebald.worker-*.js`), keeping the UI responsive.
- **No COOP/COEP or `SharedArrayBuffer` Required:** `hash-wasm` decodes its embedded WASM binary into a standard non-shared `ArrayBuffer` and compiles it with `WebAssembly.compile()`. No `Cross-Origin-Opener-Policy` or `Cross-Origin-Embedder-Policy` headers are needed.
- **Zero External Network Calls After Load:** No CDNs, remote Google Fonts, external `.wasm` fetches, or analytics. Both 2,048-word ASCII lexicons (`lexicon_v1.txt` and `lexicon_v2_nouns.txt`, SHA-256 verified at runtime) are bundled directly inside the static assets.
- **Client Storage Hygiene:** Zero `sessionStorage`. `localStorage` is used solely for the UI theme preference key (`vfd-theme`: `"gaslight"` or `"folio"`). Passphrases, plaintexts, and passphrase strength scores are never persisted, logged, or sent over the network.

---

## 2. Reproducible Static Build Steps

Prerequisites: Node.js 22+ and `npm`.

```bash
cd web
npm ci
npm run typecheck
npm run build
npm test
```

What this produces (`v1.2.0` exact build sizes):
- `web/dist/index.html` — `13,708 B` (`13.39 KiB`) | gzip `3,285 B` (`3.21 KiB`) — Dispatch Desk entry page.
- `web/dist/assets/index-CwNOhHow.css` — `12,440 B` (`12.15 KiB`) | gzip `2,879 B` (`2.81 KiB`) — Bundled *Bureaucratic Nocturne* stylesheet.
- `web/dist/assets/index-BBKmAAgx.js` — `37,831 B` (`36.94 KiB`) | gzip `12,038 B` (`11.76 KiB`) — Main UI bundle (includes offline passphrase estimator).
- `web/dist/assets/sebald.worker-CMHt3BK0.js` — `159,081 B` (`155.35 KiB`) | gzip `53,415 B` (`52.16 KiB`) — Same-origin module Web Worker chunk (includes `lexicon_v1`, `lexicon_v2_nouns`, `0x20`/`0x21` codecs, and WASM Argon2id).

Note: `npm test` includes automated static security audits over `web/index.html`, `web/src/`, `firebase.json`, and the compiled `web/dist/` output. Always run `npm run build` before `npm test`.

---

## 3. Firebase Hosting Deployment

No private `.firebaserc` project ID is committed to this repository. Bind your target Firebase project locally before deploying.

### A. One-Time Local Project Binding

```bash
# Authenticate (use FIREBASE_TOKEN / service account in CI, or standard CLI login locally)
firebase use --add
# Select the Secure Data Research Firebase project and assign an alias (e.g., prod).
# Keep the generated .firebaserc local / uncommitted or manage it inside your private ops repo.
```

### B. Preview Channel UAT

Deploy to a temporary preview URL first for UAT:

```bash
firebase hosting:channel:deploy uat --expires 7d
```

### C. Live Production Release

Once UAT passes, deploy to the live channel:

```bash
firebase deploy --only hosting
```

### D. Custom Domain Mapping

Map a dedicated subdomain in the Firebase Console (`Hosting → Add custom domain`), for example:

- **Suggested host:** `sebald.whalegames.net`
- Create the DNS `A` / `TXT` verification records provided by Firebase Hosting and wait for automated TLS certificate provisioning.

---

## 4. Security & Cache Headers (`firebase.json`)

The root `firebase.json` serves `web/dist` with:

| Path Pattern | Header | Value |
| :--- | :--- | :--- |
| `/assets/**` | `Cache-Control` | `public, max-age=31536000, immutable` |
| `/` and `/index.html` | `Cache-Control` | `no-cache` |
| `**` | `Content-Security-Policy` | `default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` |
| `**` | `X-Content-Type-Options` | `nosniff` |
| `**` | `Referrer-Policy` | `no-referrer` |
| `**` | `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |

Notes:
- `'wasm-unsafe-eval'` permits in-memory `WebAssembly.compile()` / `WebAssembly.instantiate()` for `hash-wasm` Argon2id **without** enabling JavaScript `'unsafe-eval'`.
- The deprecated `interest-cohort=()` token is intentionally omitted to avoid Chromium DevTools unrecognized-feature warnings.

---

## 5. Post-Deploy Verification Checklist

1. **HTTP Security Headers Check:**
   ```bash
   curl -sI https://sebald.whalegames.net/ | grep -iE 'content-security-policy|x-content-type-options|referrer-policy|permissions-policy|cache-control'
   ```
   Confirm every header matches Section 4 above.

2. **DevTools Zero-Network Check:**
   - Open the deployed URL in a fresh browser window with **DevTools → Network** and **Console** open.
   - Verify **zero CSP violations** and **zero console errors** on load.
   - Clear the Network log after the page and worker finish loading.
   - Run an **Encode Dispatch** (e.g., `Archival Correspondence (0x01)`) and then a **Decode Dispatch**.
   - Confirm the Network tab shows **zero outbound requests** during both operations.

3. **Storage Check:**
   - Toggle the theme between **Gaslight Room** and **Archival Folio**.
   - In **DevTools → Application → Storage**, confirm:
     - `localStorage` contains **only** `vfd-theme`.
     - `sessionStorage` is completely empty.

4. **Cross-Version Interop Check (`Python v1.2.0 CLI ↔ Web v1.2.0`):**
   - Encode with Python `v1.2.0` CLI:
     ```bash
     printf "Field verification dispatch." \
       | .venv/bin/sebald encode --format field-log --body-only --output /tmp/cli_dispatch.txt
     ```
   - Paste `/tmp/cli_dispatch.txt` into the hosted Web `v1.2.0` **Decode Dispatch** tab with the same passphrase and confirm identical plaintext, `0x21` protocol version, and `Naturalist Field Log (0x02)` metadata.
   - Encode a message in the hosted Web `v1.2.0` UI using **Archival Correspondence (`0x01`)**, click **Copy Body Only**, save to `/tmp/web_body.txt`, and decode with:
     ```bash
     .venv/bin/sebald decode --input /tmp/web_body.txt --telemetry
     ```
   - Remove the temporary files afterward (`rm -f /tmp/cli_dispatch.txt /tmp/web_body.txt`).

5. **Passphrase Guardrail & Legacy `0x20` Decode UAT Check:**
   - Enter a weak passphrase (e.g., `alpha beta gamma`) on **Encode Dispatch** and confirm the live warning appears and **Seal Dispatch** remains disabled until the acknowledgement checkbox is checked.
   - Switch to **Decode Dispatch** and verify a legacy `0x20` dispatch (e.g., `tests/steganalysis/fixtures/frozen_v0x20_dispatch.json`) decodes cleanly regardless of passphrase strength.

---

## 6. Third-Party License Attribution

Because Vite strips `/*! ... */` legal banner comments from minified `web/dist/` JS chunks to preserve a strict zero-URL static bundle audit, attribution for the bundled Argon2id WASM dependency is recorded here:

- **`hash-wasm` (`4.13.0`)** — MIT License, © Dani Biro (`https://www.npmjs.com/package/hash-wasm`).

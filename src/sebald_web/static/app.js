/* Sebald 2.0 — Dispatch Desk Client (Offline ES Module) */

const THEME_STORAGE_KEY = "vfd-theme";
const MAX_PLAINTEXT_BYTES = 256;
const BUCKET_TIERS = [32, 64, 128, 256];
const BODY_START_MARKER = "--- BEGIN DISPATCH BODY ---";
const BODY_END_MARKER = "--- END DISPATCH BODY ---";
const textEncoder = new TextEncoder();

// BEGIN_PASSPHRASE_ESTIMATOR
const _PW_WEAK_THRESHOLD = 55;
const _PW_WORD_SPLIT_RE = /[\s\-_./:,;]+/u;
const _PW_YEAR_RE = /(?:19|20)\d{2}/;
const _PW_WS_RE = /^\s$/u;
const _PW_COMMON_EXACT = new Set([
  "password", "passw0rd", "qwerty", "azerty", "asdfgh", "zxcvbn", "letmein",
  "welcome", "admin", "login", "master", "dragon", "monkey", "shadow",
  "football", "baseball", "iloveyou", "sunshine", "princess", "secret",
  "passphrase", "sebald", "changeme", "default", "testing", "trustno1",
  "123456", "1234567", "12345678", "123456789", "000000", "111111",
  "654321", "987654", "correcthorse", "correcthorsebatterystaple", "abc123",
]);
const _PW_HIGH_RISK = [
  "password", "passw0rd", "passphrase", "qwerty", "123456", "sebald",
  "letmein", "admin", "welcome", "changeme", "correcthorse",
];
const _PW_KB_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890"];
const _PW_LABELS = {
  empty: "No Passphrase Recorded",
  deficient: "Insufficient Seal",
  marginal: "Marginal Seal",
  acceptable: "Standard Seal",
  resolute: "Archive-Grade Seal",
};

function _pwIsLower(ch) { return ch >= "a" && ch <= "z"; }
function _pwIsUpper(ch) { return ch >= "A" && ch <= "Z"; }
function _pwIsDigit(ch) { return ch >= "0" && ch <= "9"; }
function _pwSliceEq(chars, a, b, len) {
  for (let o = 0; o < len; o += 1) {
    if (chars[a + o] !== chars[b + o]) return false;
  }
  return true;
}
function _pwHasRepeatedChar(chars) {
  for (let i = 0; i < chars.length - 2; i += 1) {
    if (chars[i] === chars[i + 1] && chars[i + 1] === chars[i + 2]) return true;
  }
  return false;
}
function _pwHasRepeatedChunk(chars) {
  const n = chars.length;
  for (let k = 2; k <= 6; k += 1) {
    if (n < k * 2) break;
    for (let i = 0; i <= n - 2 * k; i += 1) {
      if (_pwSliceEq(chars, i, i + k, k)) return true;
    }
    if (n >= k * 3) {
      for (let i = 0; i <= n - k; i += 1) {
        let count = 1;
        let j = i + k;
        while (j <= n - k) {
          if (_pwSliceEq(chars, i, j, k)) {
            count += 1;
            if (count >= 3) return true;
            j += k;
          } else {
            j += 1;
          }
        }
      }
    }
  }
  return false;
}
function _pwHasRun(lowered) {
  const lchars = Array.from(lowered);
  const n = lchars.length;
  if (n < 4) return false;
  for (let i = 0; i <= n - 4; i += 1) {
    const c0 = lchars[i], c1 = lchars[i + 1], c2 = lchars[i + 2], c3 = lchars[i + 3];
    if (
      (_pwIsLower(c0) || _pwIsDigit(c0)) &&
      (_pwIsLower(c1) || _pwIsDigit(c1)) &&
      (_pwIsLower(c2) || _pwIsDigit(c2)) &&
      (_pwIsLower(c3) || _pwIsDigit(c3))
    ) {
      const o0 = c0.charCodeAt(0), o1 = c1.charCodeAt(0), o2 = c2.charCodeAt(0), o3 = c3.charCodeAt(0);
      if (
        (o1 - o0 === 1 && o2 - o1 === 1 && o3 - o2 === 1) ||
        (o0 - o1 === 1 && o1 - o2 === 1 && o2 - o3 === 1)
      ) return true;
    }
  }
  for (const row of _PW_KB_ROWS) {
    const rev = Array.from(row).reverse().join("");
    for (const target of [row, rev]) {
      for (let i = 0; i <= target.length - 4; i += 1) {
        if (lowered.includes(target.slice(i, i + 4))) return true;
      }
    }
  }
  return false;
}
function estimatePassphraseStrength(passphrase) {
  if (typeof passphrase !== "string" || passphrase.trim() === "") {
    return { tier: "empty", label: _PW_LABELS.empty, isWeak: true, guidance: ["Provide a non-empty passphrase."] };
  }
  const utf8Len = textEncoder.encode(passphrase).length;
  const chars = Array.from(passphrase);
  const charLen = chars.length;
  const lowered = passphrase.toLowerCase();
  let score = 0;
  const guidance = [];
  if (utf8Len < 8) {
    guidance.push("Use at least 16 characters or 4+ distinct words.");
  } else if (utf8Len < 12) {
    score += 8;
    guidance.push("Extend length to 16+ characters or 4+ distinct words.");
  } else if (utf8Len < 16) {
    score += 16;
  } else if (utf8Len < 24) {
    score += 28;
  } else if (utf8Len < 32) {
    score += 38;
  } else {
    score += 46;
  }
  const seenWords = new Set();
  let totalWordChars = 0;
  for (const token of lowered.split(_PW_WORD_SPLIT_RE)) {
    const tokenLen = Array.from(token).length;
    if (tokenLen >= 3 && !seenWords.has(token)) {
      seenWords.add(token);
      totalWordChars += tokenLen;
    }
  }
  const uniqueWordCount = seenWords.size;
  if (uniqueWordCount >= 4) {
    score += totalWordChars >= 4 * uniqueWordCount ? 28 : 20;
  } else if (uniqueWordCount === 3 && utf8Len < 24) {
    guidance.push("Add a fourth distinct word to strengthen the passphrase.");
  }
  let hasLower = false, hasUpper = false, hasDigit = false, hasOther = false;
  for (const ch of chars) {
    if (_pwIsLower(ch)) hasLower = true;
    else if (_pwIsUpper(ch)) hasUpper = true;
    else if (_pwIsDigit(ch)) hasDigit = true;
    else if (!_PW_WS_RE.test(ch)) hasOther = true;
  }
  const classes = Number(hasLower) + Number(hasUpper) + Number(hasDigit) + Number(hasOther);
  if (classes === 2) score += 8;
  else if (classes === 3) score += 16;
  else if (classes >= 4) score += 24;
  const uniqueChars = new Set(chars).size;
  const ratioPct = Math.floor((uniqueChars * 100) / Math.max(1, charLen));
  if (ratioPct >= 70) score += 6;
  else if (ratioPct < 40 && charLen >= 6) {
    score -= 15;
    guidance.push("Avoid repeating the same characters or patterns.");
  }
  let alphaOnly = "", alnumOnly = "";
  for (const ch of Array.from(lowered)) {
    if (_pwIsLower(ch)) { alphaOnly += ch; alnumOnly += ch; }
    else if (_pwIsDigit(ch)) { alnumOnly += ch; }
  }
  if (
    _PW_COMMON_EXACT.has(alphaOnly) ||
    _PW_COMMON_EXACT.has(alnumOnly) ||
    ((uniqueWordCount < 4 || utf8Len < 20) && _PW_HIGH_RISK.some((s) => lowered.includes(s)))
  ) {
    score -= 35;
    guidance.push("Avoid common words, keyboard layouts, or predictable terms.");
  }
  if (utf8Len < 20 && _PW_YEAR_RE.test(passphrase)) {
    score -= 10;
    guidance.push("Avoid predictable years or dates.");
  }
  if (_pwHasRepeatedChar(chars)) {
    score -= 15;
    guidance.push("Avoid repeated characters or chunks.");
  }
  if (_pwHasRepeatedChunk(chars)) {
    score -= 15;
    guidance.push("Avoid repeated characters or chunks.");
  }
  if (_pwHasRun(lowered)) {
    score -= 15;
    guidance.push("Avoid sequential letters, digits, or keyboard runs.");
  }
  const clamped = Math.max(0, Math.min(100, score));
  const tier = clamped < 35 ? "deficient" : clamped < _PW_WEAK_THRESHOLD ? "marginal" : clamped < 80 ? "acceptable" : "resolute";
  const isWeak = clamped < _PW_WEAK_THRESHOLD;
  if (isWeak && guidance.length === 0) {
    guidance.push("Add a fourth distinct word or mix character classes.");
  }
  const deduped = [];
  if (isWeak) {
    const seenG = new Set();
    for (const item of guidance) {
      if (!seenG.has(item)) {
        seenG.add(item);
        deduped.push(item);
        if (deduped.length >= 3) break;
      }
    }
  }
  return { tier, label: _PW_LABELS[tier], isWeak, guidance: deduped };
}
// END_PASSPHRASE_ESTIMATOR

const state = {
  formats: [],
  capacity: [],
  selectedFormatSlug: "neutral",
  encodeResult: null,
  decodeResult: null,
};

function byId(id) {
  return document.getElementById(id);
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function applyTheme(theme) {
  const normalized = theme === "folio" ? "folio" : "gaslight";
  document.documentElement.setAttribute("data-theme", normalized);
  const toggleBtn = byId("theme-toggle");
  if (toggleBtn) {
    toggleBtn.textContent = normalized === "folio" ? "Gaslight Room" : "Archival Folio";
  }
}

function loadTheme() {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    applyTheme(saved === "folio" ? "folio" : "gaslight");
  } catch {
    applyTheme("gaslight");
  }
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme");
  const next = current === "folio" ? "gaslight" : "folio";
  applyTheme(next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    /* ignore storage restrictions */
  }
}

function countUtf8Bytes(text) {
  return textEncoder.encode(text).length;
}

function countCoverWords(text) {
  const normalized = text
    .normalize("NFKC")
    .replace(/[\u00ad\u200b\u200c\u200d\ufeff]/g, "")
    .replace(/[\u2010-\u2015\u2212-]+/g, " ")
    .trim();
  if (!normalized) {
    return 0;
  }
  let count = 0;
  for (const raw of normalized.split(/\s+/)) {
    const cleaned = raw.replace(/^[\p{P}\p{S}]+|[\p{P}\p{S}]+$/gu, "");
    if (cleaned.length > 0) {
      count += 1;
    }
  }
  return count;
}

function activeTierInfo() {
  const byteLen = countUtf8Bytes(byId("encode-plaintext").value);
  const overrideRaw = byId("bucket-override").value;
  if (overrideRaw) {
    const overrideSize = Number(overrideRaw);
    const matched = state.capacity.find((t) => t.max_plaintext_bytes === overrideSize);
    if (matched) {
      return matched;
    }
  }
  for (const size of BUCKET_TIERS) {
    if (byteLen <= size) {
      const matched = state.capacity.find((t) => t.max_plaintext_bytes === size);
      if (matched) {
        return matched;
      }
    }
  }
  return state.capacity[state.capacity.length - 1] || null;
}

function updateByteBudget() {
  const plaintext = byId("encode-plaintext").value;
  const byteLen = countUtf8Bytes(plaintext);
  const overBudget = byteLen > MAX_PLAINTEXT_BYTES;
  const overrideSelect = byId("bucket-override");

  for (const option of overrideSelect.options) {
    if (!option.value) {
      continue;
    }
    const size = Number(option.value);
    option.disabled = byteLen > size;
  }
  if (overrideSelect.value && byteLen > Number(overrideSelect.value)) {
    overrideSelect.value = "";
  }

  let activeSize = 256;
  if (overrideSelect.value) {
    activeSize = Number(overrideSelect.value);
  } else {
    for (const size of BUCKET_TIERS) {
      if (byteLen <= size) {
        activeSize = size;
        break;
      }
    }
  }

  const tierLabel =
    { 32: "Micro", 64: "Standard", 128: "Extended", 256: "Maximum" }[activeSize] || "Maximum";
  const counter = byId("byte-counter");
  counter.textContent = overBudget
    ? `${byteLen} / ${MAX_PLAINTEXT_BYTES} B · OVER BUDGET`
    : `${byteLen} / ${MAX_PLAINTEXT_BYTES} B · ${tierLabel} (${activeSize} B)`;
  counter.classList.toggle("over-budget", overBudget);

  const fill = byId("byte-meter-fill");
  const pct = Math.min(100, (byteLen / MAX_PLAINTEXT_BYTES) * 100);
  fill.style.width = `${pct.toFixed(1)}%`;
  fill.classList.toggle("over-budget", overBudget);

  document.querySelectorAll(".meter-ticks span").forEach((el) => {
    const tier = Number(el.getAttribute("data-tier"));
    el.classList.toggle("active-tier", !overBudget && tier === activeSize);
    el.classList.toggle("over-budget", overBudget);
  });

  byId("encode-budget-stamp").hidden = !overBudget;
  updateCoverBudget();
}

function updateCoverBudget() {
  const customSection = byId("custom-cover-section");
  if (customSection.hidden) {
    return;
  }
  const words = countCoverWords(byId("custom-cover-text").value);
  const counter = byId("cover-word-counter");
  counter.textContent = `${words} ${words === 1 ? "word" : "words"}`;

  const tier = activeTierInfo();
  const hint = byId("cover-budget-hint");
  if (tier) {
    const short = words < tier.mean_words;
    counter.classList.toggle("over-budget", words < tier.total_slots);
    hint.textContent =
      `Tier ${tier.name} (${tier.max_plaintext_bytes} B): typical ~${tier.mean_words} words, ` +
      `worst-case ${tier.worst_case_words} words.` +
      (short ? " Additional prose may be required depending on random stride." : "");
  } else {
    hint.textContent = "";
  }
}

function setStamp(el, text, variant) {
  el.textContent = text;
  el.className = `stamp ${variant}`;
  el.hidden = false;
}

function hideStamp(el) {
  el.hidden = true;
  el.textContent = "";
  el.className = "stamp";
}

function renderFormats() {
  const container = byId("format-cards");
  container.replaceChildren();

  for (const fmt of state.formats) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "format-card";
    btn.setAttribute("role", "radio");
    btn.setAttribute("data-slug", fmt.slug);
    btn.setAttribute("aria-checked", String(fmt.slug === state.selectedFormatSlug));

    const top = document.createElement("div");
    top.className = "format-card-top";

    const name = document.createElement("span");
    name.className = "format-name";
    name.textContent = fmt.name;

    const hex = document.createElement("span");
    hex.className = "format-hex";
    hex.textContent = fmt.protocol_hex ? `${fmt.carrier_hex} · ${fmt.protocol_hex}` : fmt.carrier_hex;

    top.append(name, hex);

    const desc = document.createElement("span");
    desc.className = "format-desc";
    desc.textContent = fmt.description;

    const tags = document.createElement("div");
    tags.className = "tag-row";
    for (const tag of fmt.aesthetic_tags) {
      const chip = document.createElement("span");
      chip.className = "tag-chip";
      chip.textContent = tag;
      tags.append(chip);
    }

    btn.append(top, desc, tags);
    btn.addEventListener("click", () => selectFormat(fmt.slug));
    container.append(btn);
  }
}

function selectFormat(slug) {
  state.selectedFormatSlug = slug;
  document.querySelectorAll(".format-card").forEach((card) => {
    card.setAttribute("aria-checked", String(card.getAttribute("data-slug") === slug));
  });
  const selected = state.formats.find((fmt) => fmt.slug === slug);
  byId("custom-cover-section").hidden = !(selected && selected.requires_cover_text);
  updateCoverBudget();
}

function renderCapacityTable() {
  const tbody = byId("capacity-tbody");
  tbody.replaceChildren();

  for (const tier of state.capacity) {
    const tr = document.createElement("tr");
    const cells = [
      tier.name,
      `${tier.max_plaintext_bytes} B`,
      `${tier.wire_bytes} B`,
      String(tier.payload_slots),
      String(tier.payload_pad_bits),
      String(tier.total_slots),
      `~${tier.mean_words}`,
      String(tier.worst_case_words),
    ];
    for (const value of cells) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.append(td);
    }
    tbody.append(tr);
  }
}

function renderEncodePreview() {
  const preview = byId("encode-preview");
  const legend = byId("cadence-legend");
  const reveal = byId("reveal-cadence").checked;

  if (!state.encodeResult) {
    preview.classList.add("empty-state");
    preview.textContent = "No dispatch sealed yet. Compose a message, choose a carrier, and seal.";
    legend.hidden = true;
    return;
  }

  preview.classList.remove("empty-state");
  const rawText = state.encodeResult.dispatch_text;

  if (!reveal) {
    preview.textContent = rawText;
    legend.hidden = true;
    return;
  }

  legend.hidden = false;
  const spans = state.encodeResult.slot_map.highlight_spans || [];
  const chars = Array.from(rawText);
  const fragment = document.createDocumentFragment();
  let cursor = 0;

  for (const span of spans) {
    const start = Number(span.start);
    const end = Number(span.end);
    if (start < cursor || end > chars.length || start >= end) {
      continue;
    }
    if (start > cursor) {
      fragment.append(document.createTextNode(chars.slice(cursor, start).join("")));
    }
    const mark = document.createElement("mark");
    mark.className =
      span.kind === "preamble"
        ? "cadence-slot cadence-preamble"
        : "cadence-slot cadence-payload";
    mark.textContent = chars.slice(start, end).join("");
    fragment.append(mark);
    cursor = end;
  }

  if (cursor < chars.length) {
    fragment.append(document.createTextNode(chars.slice(cursor).join("")));
  }

  preview.replaceChildren(fragment);
}

function resetPassphraseStrengthUI() {
  const meter = byId("passphrase-strength");
  const fill = byId("passphrase-strength-fill");
  const label = byId("passphrase-strength-label");
  const guidanceList = byId("passphrase-strength-guidance");
  const confirmWrap = byId("weak-passphrase-confirm");
  const confirmBox = byId("allow-weak-passphrase");
  const submitBtn = byId("encode-submit");
  if (meter) meter.hidden = true;
  if (fill) fill.className = "strength-fill";
  if (label) {
    label.textContent = "";
    label.className = "strength-label";
  }
  if (guidanceList) {
    guidanceList.replaceChildren();
    guidanceList.hidden = true;
  }
  if (confirmWrap) confirmWrap.hidden = true;
  if (confirmBox) confirmBox.checked = false;
  if (submitBtn) submitBtn.disabled = false;
}

function updatePassphraseStrength() {
  const passInput = byId("encode-passphrase");
  const val = passInput ? passInput.value : "";
  if (!val) {
    resetPassphraseStrengthUI();
    return;
  }
  const assessment = estimatePassphraseStrength(val);
  const meter = byId("passphrase-strength");
  const fill = byId("passphrase-strength-fill");
  const label = byId("passphrase-strength-label");
  const guidanceList = byId("passphrase-strength-guidance");
  const confirmWrap = byId("weak-passphrase-confirm");
  const confirmBox = byId("allow-weak-passphrase");
  const submitBtn = byId("encode-submit");

  meter.hidden = false;
  fill.className = `strength-fill tier-${assessment.tier}`;
  label.className = `strength-label tier-${assessment.tier}`;
  label.textContent = assessment.label;

  guidanceList.replaceChildren();
  if (assessment.isWeak && assessment.guidance.length > 0) {
    for (const tip of assessment.guidance) {
      const li = document.createElement("li");
      li.textContent = tip;
      guidanceList.append(li);
    }
    guidanceList.hidden = false;
  } else {
    guidanceList.hidden = true;
  }

  if (assessment.isWeak) {
    confirmWrap.hidden = false;
    submitBtn.disabled = !confirmBox.checked;
  } else {
    confirmWrap.hidden = true;
    confirmBox.checked = false;
    submitBtn.disabled = false;
  }
}

function clearPassphrases() {
  const encPass = byId("encode-passphrase");
  const decPass = byId("decode-passphrase");
  encPass.value = "";
  decPass.value = "";
  encPass.type = "password";
  decPass.type = "password";
  byId("toggle-encode-passphrase").textContent = "Show";
  byId("toggle-decode-passphrase").textContent = "Show";
  resetPassphraseStrengthUI();
}

function clearTransientErrors() {
  const encErr = byId("encode-error");
  const decErr = byId("decode-error");
  encErr.hidden = true;
  encErr.textContent = "";
  decErr.hidden = true;
  decErr.textContent = "";
  byId("copy-feedback").hidden = true;
  byId("decode-copy-feedback").hidden = true;
}

function switchTab(target) {
  const isEncode = target === "encode";
  const tabEncode = byId("tab-encode");
  const tabDecode = byId("tab-decode");
  const panelEncode = byId("panel-encode");
  const panelDecode = byId("panel-decode");

  tabEncode.setAttribute("aria-selected", String(isEncode));
  tabEncode.tabIndex = isEncode ? 0 : -1;
  tabDecode.setAttribute("aria-selected", String(!isEncode));
  tabDecode.tabIndex = isEncode ? -1 : 0;

  panelEncode.hidden = !isEncode;
  panelDecode.hidden = isEncode;

  clearPassphrases();
  clearTransientErrors();
}

function extractDispatchBody(text) {
  const lines = String(text).split(/\r?\n/);
  const startIndices = [];
  const endIndices = [];
  for (let i = 0; i < lines.length; i += 1) {
    const trimmed = lines[i].trim();
    if (trimmed === BODY_START_MARKER) {
      startIndices.push(i);
    }
    if (trimmed === BODY_END_MARKER) {
      endIndices.push(i);
    }
  }
  if (startIndices.length === 1 && endIndices.length === 1 && endIndices[0] > startIndices[0]) {
    return {
      framed: true,
      body: lines.slice(startIndices[0] + 1, endIndices[0]).join("\n"),
    };
  }
  return { framed: false, body: String(text) };
}

function updateCopyBodyButton() {
  const btn = byId("btn-copy-body");
  if (!btn) {
    return;
  }
  if (!state.encodeResult) {
    btn.disabled = true;
    btn.title = "Available for framed carriers (0x01–0x05)";
    return;
  }
  const extracted = extractDispatchBody(state.encodeResult.dispatch_text);
  btn.disabled = !extracted.framed;
  btn.title = extracted.framed
    ? "Copy body prose only without V.F.D. headers or markers"
    : "Available for framed carriers (0x01–0x05)";
}

function wipeDesk() {
  byId("encode-plaintext").value = "";
  byId("bucket-override").value = "";
  byId("custom-cover-text").value = "";
  byId("decode-text").value = "";
  byId("reveal-cadence").checked = false;
  clearPassphrases();
  clearTransientErrors();

  state.encodeResult = null;
  state.decodeResult = null;

  hideStamp(byId("encode-status-stamp"));
  hideStamp(byId("decode-status-stamp"));
  byId("encode-telemetry").hidden = true;
  byId("encode-toolbar").hidden = true;
  updateCopyBodyButton();
  byId("decode-metadata").hidden = true;
  byId("decode-toolbar").hidden = true;

  renderEncodePreview();
  const decPreview = byId("decode-preview");
  decPreview.classList.add("empty-state");
  decPreview.textContent = "Awaiting dispatch text and passphrase for verification.";

  updateByteBudget();
}

async function copyText(text, feedbackEl, message = "Copied to clipboard.") {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.left = "-9999px";
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  feedbackEl.textContent = message;
  feedbackEl.hidden = false;
}

function downloadBlob(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function buildPrintableHtml(result) {
  const t = result.telemetry;
  const escapedBody = escapeHtml(result.dispatch_text);
  const escapedCarrier = escapeHtml(`${t.carrier_name} (${t.carrier_hex})`);
  const escapedBucket = escapeHtml(`${t.bucket_name} (${t.bucket_size} B)`);
  const escapedStats = escapeHtml(
    `${t.total_slots} slots (${t.preamble_slot_count} preamble / ${t.payload_slot_count} payload) · ${t.total_tokens} tokens`
  );

  return [
    "<!DOCTYPE html>",
    '<html lang="en">',
    "<head>",
    '<meta charset="utf-8">',
    "<title>V.F.D. Folio Dispatch</title>",
    "<style>",
    "body{margin:2rem auto;max-width:740px;padding:0 1.25rem;background:#f5efe4;color:#221d18;font-family:'Iowan Old Style','Palatino Linotype',Georgia,serif;line-height:1.65;}",
    "header{border-bottom:2px solid #221d18;padding-bottom:.75rem;margin-bottom:1.25rem;display:flex;justify-content:space-between;align-items:baseline;gap:1rem;}",
    "h1{margin:0;font-size:1.25rem;letter-spacing:.08em;}",
    ".stamp{border:1.5px solid #9b2c2c;color:#9b2c2c;padding:.15rem .5rem;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.7rem;font-weight:700;letter-spacing:.08em;}",
    ".meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:.5rem;margin-bottom:1.25rem;padding:.65rem .8rem;border:1px solid #c9bba1;background:#faf6ee;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.75rem;}",
    ".meta strong{display:block;font-size:.66rem;text-transform:uppercase;color:#6a5f50;letter-spacing:.05em;}",
    "pre{margin:0;white-space:pre-wrap;word-break:break-word;font-family:'Iowan Old Style','Palatino Linotype',Georgia,serif;font-size:1rem;line-height:1.7;padding:1rem;border:1px solid #c9bba1;background:#faf6ee;}",
    "footer{margin-top:1.5rem;padding-top:.6rem;border-top:1px solid #c9bba1;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.7rem;color:#6a5f50;}",
    "@media print{body{background:#ffffff;margin:0;max-width:none;}.meta,pre{background:#ffffff;}}",
    "</style>",
    "</head>",
    "<body>",
    "<header><h1>V.F.D. &mdash; Archival Folio Dispatch</h1><span class=\"stamp\">DISPATCH SEALED</span></header>",
    `<section class="meta"><div><strong>Carrier</strong>${escapedCarrier}</div><div><strong>Bucket</strong>${escapedBucket}</div><div><strong>Cadence Summary</strong>${escapedStats}</div></section>`,
    `<pre>${escapedBody}</pre>`,
    "<footer>V.F.D. &middot; Sebald 2.0 Local Archive &middot; Offline Folio Card</footer>",
    "</body>",
    "</html>",
  ].join("\n");
}

function wirePasswordToggle(inputId, btnId) {
  const input = byId(inputId);
  const btn = byId(btnId);
  btn.addEventListener("click", () => {
    const revealing = input.type === "password";
    input.type = revealing ? "text" : "password";
    btn.textContent = revealing ? "Hide" : "Show";
  });
}

async function handleEncodeSubmit(event) {
  event.preventDefault();
  clearTransientErrors();

  const submitBtn = byId("encode-submit");
  const errorEl = byId("encode-error");
  const statusStamp = byId("encode-status-stamp");
  const overrideRaw = byId("bucket-override").value;
  const selectedFmt = state.formats.find((fmt) => fmt.slug === state.selectedFormatSlug);

  const payload = {
    plaintext: byId("encode-plaintext").value,
    passphrase: byId("encode-passphrase").value,
    carrier_id: state.selectedFormatSlug,
    bucket_override: overrideRaw ? Number(overrideRaw) : null,
    cover_text:
      selectedFmt && selectedFmt.requires_cover_text
        ? byId("custom-cover-text").value
        : null,
    allow_weak_passphrase: Boolean(byId("allow-weak-passphrase").checked),
  };

  submitBtn.disabled = true;
  submitBtn.textContent = "Sealing...";
  try {
    const res = await fetch("/api/encode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      state.encodeResult = null;
      byId("encode-telemetry").hidden = true;
      byId("encode-toolbar").hidden = true;
      updateCopyBodyButton();
      renderEncodePreview();
      errorEl.textContent = data.error || "Unable to seal dispatch.";
      errorEl.hidden = false;
      setStamp(
        statusStamp,
        data.code === "BUDGET_EXCEEDED"
          ? "BUDGET EXCEEDED"
          : data.code === "WEAK_PASSPHRASE"
            ? "WEAK PASSPHRASE"
            : "CONFIGURATION ERROR",
        "stamp-budget"
      );
      return;
    }

    state.encodeResult = data;
    const t = data.telemetry;
    byId("tele-carrier").textContent = `${t.carrier_name} (${t.carrier_hex})`;
    byId("tele-bucket").textContent = `${t.bucket_name} (${t.bucket_size} B)`;
    byId("tele-slots").textContent = `${t.total_slots} (${t.preamble_slot_count} / ${t.payload_slot_count})`;
    byId("tele-words").textContent = String(t.total_tokens);
    byId("encode-telemetry").hidden = false;
    byId("encode-toolbar").hidden = false;
    updateCopyBodyButton();
    setStamp(statusStamp, "DISPATCH SEALED", "stamp-sealed");
    renderEncodePreview();
  } catch {
    errorEl.textContent = "Unable to reach the local loopback server.";
    errorEl.hidden = false;
    setStamp(statusStamp, "CONFIGURATION ERROR", "stamp-failed");
  } finally {
    submitBtn.textContent = "Seal Dispatch";
    updatePassphraseStrength();
  }
}

async function handleDecodeSubmit(event) {
  event.preventDefault();
  clearTransientErrors();

  const submitBtn = byId("decode-submit");
  const errorEl = byId("decode-error");
  const statusStamp = byId("decode-status-stamp");
  const preview = byId("decode-preview");

  const payload = {
    dispatch_text: byId("decode-text").value,
    passphrase: byId("decode-passphrase").value,
  };

  submitBtn.disabled = true;
  submitBtn.textContent = "Verifying...";
  try {
    const res = await fetch("/api/decode", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      state.decodeResult = null;
      byId("decode-metadata").hidden = true;
      byId("decode-toolbar").hidden = true;
      preview.classList.add("empty-state");
      preview.textContent = "Verification failed. No plaintext released.";
      errorEl.textContent = data.error || "Verification failed.";
      errorEl.hidden = false;
      setStamp(statusStamp, "VERIFICATION FAILED", "stamp-failed");
      return;
    }

    state.decodeResult = data;
    const m = data.metadata;
    byId("dec-tele-carrier").textContent = `${m.carrier_name} (${m.carrier_hex})`;
    byId("dec-tele-bucket").textContent = `${m.bucket_name} (${m.bucket_size} B)`;
    byId("decode-metadata").hidden = false;
    byId("decode-toolbar").hidden = false;
    preview.classList.remove("empty-state");
    preview.textContent = data.plaintext;
    setStamp(statusStamp, "FILED", "stamp-filed");
  } catch {
    errorEl.textContent = "Unable to reach the local loopback server.";
    errorEl.hidden = false;
    setStamp(statusStamp, "VERIFICATION FAILED", "stamp-failed");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Verify & Decode";
  }
}

async function init() {
  loadTheme();

  byId("theme-toggle").addEventListener("click", toggleTheme);
  byId("wipe-desk").addEventListener("click", wipeDesk);
  byId("tab-encode").addEventListener("click", () => switchTab("encode"));
  byId("tab-decode").addEventListener("click", () => switchTab("decode"));
  byId("encode-plaintext").addEventListener("input", updateByteBudget);
  byId("encode-passphrase").addEventListener("input", updatePassphraseStrength);
  byId("allow-weak-passphrase").addEventListener("change", updatePassphraseStrength);
  byId("bucket-override").addEventListener("change", updateByteBudget);
  byId("custom-cover-text").addEventListener("input", updateCoverBudget);
  byId("reveal-cadence").addEventListener("change", renderEncodePreview);
  byId("encode-form").addEventListener("submit", handleEncodeSubmit);
  byId("decode-form").addEventListener("submit", handleDecodeSubmit);

  wirePasswordToggle("encode-passphrase", "toggle-encode-passphrase");
  wirePasswordToggle("decode-passphrase", "toggle-decode-passphrase");

  byId("btn-copy-dispatch").addEventListener("click", () => {
    if (state.encodeResult) {
      copyText(state.encodeResult.dispatch_text, byId("copy-feedback"));
    }
  });
  byId("btn-copy-body").addEventListener("click", () => {
    if (!state.encodeResult) {
      return;
    }
    const extracted = extractDispatchBody(state.encodeResult.dispatch_text);
    if (extracted.framed) {
      copyText(
        extracted.body,
        byId("copy-feedback"),
        "Body copied to clipboard (chrome and markers stripped)."
      );
    }
  });
  byId("btn-download-txt").addEventListener("click", () => {
    if (state.encodeResult) {
      downloadBlob("vfd-dispatch.txt", state.encodeResult.dispatch_text + "\n", "text/plain;charset=utf-8");
    }
  });
  byId("btn-download-md").addEventListener("click", () => {
    if (!state.encodeResult) {
      return;
    }
    const t = state.encodeResult.telemetry;
    const md = [
      "# V.F.D. Archival Dispatch",
      "",
      `- **Carrier:** ${t.carrier_name} (\`${t.carrier_hex}\`)`,
      `- **Bucket:** ${t.bucket_name} (${t.bucket_size} B)`,
      `- **Slots:** ${t.total_slots} (${t.preamble_slot_count} preamble / ${t.payload_slot_count} payload)`,
      `- **Tokens:** ${t.total_tokens}`,
      "",
      "---",
      "",
      state.encodeResult.dispatch_text,
      "",
    ].join("\n");
    downloadBlob("vfd-dispatch.md", md, "text/markdown;charset=utf-8");
  });
  byId("btn-download-html").addEventListener("click", () => {
    if (state.encodeResult) {
      downloadBlob(
        "vfd-dispatch-folio.html",
        buildPrintableHtml(state.encodeResult),
        "text/html;charset=utf-8"
      );
    }
  });
  byId("btn-copy-plaintext").addEventListener("click", () => {
    if (state.decodeResult) {
      copyText(state.decodeResult.plaintext, byId("decode-copy-feedback"));
    }
  });

  try {
    const [healthRes, formatsRes, capacityRes] = await Promise.all([
      fetch("/api/health"),
      fetch("/api/formats"),
      fetch("/api/capacity"),
    ]);
    if (healthRes.ok) {
      const health = await healthRes.json();
      byId("app-version").textContent = `v${health.version}`;
    }
    if (formatsRes.ok) {
      const fmtData = await formatsRes.json();
      state.formats = fmtData.formats || [];
      renderFormats();
      selectFormat(state.selectedFormatSlug);
    }
    if (capacityRes.ok) {
      const capData = await capacityRes.json();
      state.capacity = capData.tiers || [];
      renderCapacityTable();
    }
  } catch {
    byId("encode-error").textContent = "Unable to initialize catalog from local server.";
    byId("encode-error").hidden = false;
  }

  updateByteBudget();
}

init();

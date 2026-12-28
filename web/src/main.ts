/**
 * Sebald 2.0 (v1.2.0) — Static Client-Side Dispatch Desk Controller.
 *
 * 100% client-side execution via SebaldWorkerClient (Web Crypto + single-threaded
 * WASM Argon2id in a dedicated module Web Worker). Zero outbound network calls.
 */

import "./styles.css";

import {
  BudgetError,
  ConfigError,
  VERIFICATION_FAILED_MESSAGE,
  WeakPassphraseError,
} from "./core/errors";
import {
  LEXICON_V1_SHA256,
  LEXICON_V2_SHA256,
  PROTOCOL_VERSION,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  estimatePassphraseStrength,
} from "./core/index";
import type { CapacityTier } from "./core/stego";
import {
  BUCKET_TIERS,
  MAX_PLAINTEXT_BYTES,
  THEME_STORAGE_KEY,
  buildMarkdownExport,
  buildPrintableHtml,
  countCoverWords,
  countUtf8Bytes,
  extractDispatchBody,
} from "./ui/helpers";
import { SebaldWorkerClient } from "./worker/client";
import type {
  DecodeResultPayload,
  EncodeResultPayload,
  SerializedCarrierInfo,
} from "./worker/protocol";

export const CLIENT_VERSION = "1.2.0";
export {
  PROTOCOL_VERSION,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  LEXICON_V1_SHA256,
  LEXICON_V2_SHA256,
  SebaldWorkerClient,
};

interface DeskState {
  formats: readonly SerializedCarrierInfo[];
  capacity: readonly CapacityTier[];
  selectedFormatSlug: string;
  encodeResult: EncodeResultPayload | null;
  decodeResult: DecodeResultPayload | null;
}

const state: DeskState = {
  formats: [],
  capacity: [],
  selectedFormatSlug: "neutral",
  encodeResult: null,
  decodeResult: null,
};

const TIER_LABEL_BY_SIZE: Readonly<Record<number, string>> = Object.freeze({
  32: "Micro",
  64: "Standard",
  128: "Extended",
  256: "Maximum",
});

function requireEl<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (el === null) {
    throw new Error(`Missing required element #${id}`);
  }
  return el as T;
}

function applyTheme(theme: string): void {
  const normalized = theme === "folio" ? "folio" : "gaslight";
  document.documentElement.setAttribute("data-theme", normalized);
  const toggleBtn = document.getElementById("theme-toggle");
  if (toggleBtn !== null) {
    toggleBtn.textContent =
      normalized === "folio" ? "Gaslight Room" : "Archival Folio";
  }
}

function loadTheme(): void {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    applyTheme(saved === "folio" ? "folio" : "gaslight");
  } catch {
    applyTheme("gaslight");
  }
}

function toggleTheme(): void {
  const current = document.documentElement.getAttribute("data-theme");
  const next = current === "folio" ? "gaslight" : "folio";
  applyTheme(next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    /* ignore storage restrictions */
  }
}

function activeTierInfo(): CapacityTier | null {
  const byteLen = countUtf8Bytes(
    requireEl<HTMLTextAreaElement>("encode-plaintext").value,
  );
  const overrideRaw = requireEl<HTMLSelectElement>("bucket-override").value;
  if (overrideRaw !== "") {
    const overrideSize = Number(overrideRaw);
    const matched = state.capacity.find(
      (t) => t.max_plaintext_bytes === overrideSize,
    );
    if (matched !== undefined) {
      return matched;
    }
  }
  for (const size of BUCKET_TIERS) {
    if (byteLen <= size) {
      const matched = state.capacity.find(
        (t) => t.max_plaintext_bytes === size,
      );
      if (matched !== undefined) {
        return matched;
      }
    }
  }
  return state.capacity[state.capacity.length - 1] ?? null;
}

function updateCoverBudget(): void {
  const customSection = requireEl<HTMLElement>("custom-cover-section");
  if (customSection.hidden) {
    return;
  }
  const words = countCoverWords(
    requireEl<HTMLTextAreaElement>("custom-cover-text").value,
  );
  const counter = requireEl<HTMLElement>("cover-word-counter");
  counter.textContent = `${words} ${words === 1 ? "word" : "words"}`;

  const tier = activeTierInfo();
  const hint = requireEl<HTMLElement>("cover-budget-hint");
  if (tier !== null) {
    const isShort = words < tier.mean_words;
    counter.classList.toggle("over-budget", words < tier.total_slots);
    hint.textContent =
      `Tier ${tier.name} (${tier.max_plaintext_bytes} B): typical ~${tier.mean_words} words, ` +
      `worst-case ${tier.worst_case_words} words.` +
      (isShort
        ? " Additional prose may be required depending on random stride."
        : "");
  } else {
    hint.textContent = "";
  }
}

function updateByteBudget(): void {
  const plaintext = requireEl<HTMLTextAreaElement>("encode-plaintext").value;
  const byteLen = countUtf8Bytes(plaintext);
  const overBudget = byteLen > MAX_PLAINTEXT_BYTES;
  const overrideSelect = requireEl<HTMLSelectElement>("bucket-override");

  for (const option of Array.from(overrideSelect.options)) {
    if (option.value === "") {
      continue;
    }
    const size = Number(option.value);
    option.disabled = byteLen > size;
  }
  if (overrideSelect.value !== "" && byteLen > Number(overrideSelect.value)) {
    overrideSelect.value = "";
  }

  let activeSize = 256;
  if (overrideSelect.value !== "") {
    activeSize = Number(overrideSelect.value);
  } else {
    for (const size of BUCKET_TIERS) {
      if (byteLen <= size) {
        activeSize = size;
        break;
      }
    }
  }

  const tierLabel = TIER_LABEL_BY_SIZE[activeSize] ?? "Maximum";
  const counter = requireEl<HTMLElement>("byte-counter");
  counter.textContent = overBudget
    ? `${byteLen} / ${MAX_PLAINTEXT_BYTES} B · OVER BUDGET`
    : `${byteLen} / ${MAX_PLAINTEXT_BYTES} B · ${tierLabel} (${activeSize} B)`;
  counter.classList.toggle("over-budget", overBudget);

  const fill = requireEl<HTMLElement>("byte-meter-fill");
  const pct = Math.min(100, (byteLen / MAX_PLAINTEXT_BYTES) * 100);
  fill.style.width = `${pct.toFixed(1)}%`;
  fill.classList.toggle("over-budget", overBudget);

  document.querySelectorAll(".meter-ticks span").forEach((el) => {
    const tier = Number(el.getAttribute("data-tier"));
    el.classList.toggle("active-tier", !overBudget && tier === activeSize);
    el.classList.toggle("over-budget", overBudget);
  });

  requireEl<HTMLElement>("encode-budget-stamp").hidden = !overBudget;
  updateCoverBudget();
}

function setStamp(el: HTMLElement, text: string, variant: string): void {
  el.textContent = text;
  el.className = `stamp ${variant}`;
  el.hidden = false;
}

function hideStamp(el: HTMLElement): void {
  el.hidden = true;
  el.textContent = "";
  el.className = "stamp";
}

function selectFormat(slug: string): void {
  state.selectedFormatSlug = slug;
  document.querySelectorAll(".format-card").forEach((card) => {
    card.setAttribute(
      "aria-checked",
      String(card.getAttribute("data-slug") === slug),
    );
  });
  const selected = state.formats.find((fmt) => fmt.slug === slug);
  requireEl<HTMLElement>("custom-cover-section").hidden = !(
    selected?.requires_cover_text === true
  );
  updateCoverBudget();
}

function renderFormats(): void {
  const container = requireEl<HTMLElement>("format-cards");
  container.replaceChildren();

  for (const fmt of state.formats) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "format-card";
    btn.setAttribute("role", "radio");
    btn.setAttribute("data-slug", fmt.slug);
    btn.setAttribute(
      "aria-checked",
      String(fmt.slug === state.selectedFormatSlug),
    );

    const top = document.createElement("div");
    top.className = "format-card-top";

    const name = document.createElement("span");
    name.className = "format-name";
    name.textContent = fmt.name;

    const hex = document.createElement("span");
    hex.className = "format-hex";
    hex.textContent = fmt.carrier_hex;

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

function renderCapacityTable(): void {
  const tbody = requireEl<HTMLElement>("capacity-tbody");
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

function renderEncodePreview(): void {
  const preview = requireEl<HTMLElement>("encode-preview");
  const legend = requireEl<HTMLElement>("cadence-legend");
  const reveal = requireEl<HTMLInputElement>("reveal-cadence").checked;

  if (state.encodeResult === null) {
    preview.classList.add("empty-state");
    preview.textContent =
      "No dispatch sealed yet. Compose a message, choose a carrier, and seal.";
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
  const spans = state.encodeResult.slot_map.highlight_spans;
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
      fragment.append(
        document.createTextNode(chars.slice(cursor, start).join("")),
      );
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

function resetPassphraseStrengthUI(): void {
  const meter = requireEl<HTMLElement>("passphrase-strength");
  const fill = requireEl<HTMLElement>("passphrase-strength-fill");
  const label = requireEl<HTMLElement>("passphrase-strength-label");
  const guidanceList = requireEl<HTMLElement>("passphrase-strength-guidance");
  const confirmWrap = requireEl<HTMLElement>("weak-passphrase-confirm");
  const confirmBox = requireEl<HTMLInputElement>("allow-weak-passphrase");
  const submitBtn = requireEl<HTMLButtonElement>("encode-submit");
  meter.hidden = true;
  fill.className = "strength-fill";
  label.textContent = "";
  label.className = "strength-label";
  guidanceList.replaceChildren();
  guidanceList.hidden = true;
  confirmWrap.hidden = true;
  confirmBox.checked = false;
  submitBtn.disabled = false;
}

function updatePassphraseStrength(): void {
  const val = requireEl<HTMLInputElement>("encode-passphrase").value;
  if (val === "") {
    resetPassphraseStrengthUI();
    return;
  }
  const assessment = estimatePassphraseStrength(val);
  const meter = requireEl<HTMLElement>("passphrase-strength");
  const fill = requireEl<HTMLElement>("passphrase-strength-fill");
  const label = requireEl<HTMLElement>("passphrase-strength-label");
  const guidanceList = requireEl<HTMLElement>("passphrase-strength-guidance");
  const confirmWrap = requireEl<HTMLElement>("weak-passphrase-confirm");
  const confirmBox = requireEl<HTMLInputElement>("allow-weak-passphrase");
  const submitBtn = requireEl<HTMLButtonElement>("encode-submit");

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

function clearPassphrases(): void {
  const encPass = requireEl<HTMLInputElement>("encode-passphrase");
  const decPass = requireEl<HTMLInputElement>("decode-passphrase");
  encPass.value = "";
  decPass.value = "";
  encPass.type = "password";
  decPass.type = "password";
  requireEl<HTMLButtonElement>("toggle-encode-passphrase").textContent = "Show";
  requireEl<HTMLButtonElement>("toggle-decode-passphrase").textContent = "Show";
  resetPassphraseStrengthUI();
}

function clearTransientErrors(): void {
  const encErr = requireEl<HTMLElement>("encode-error");
  const decErr = requireEl<HTMLElement>("decode-error");
  encErr.hidden = true;
  encErr.textContent = "";
  decErr.hidden = true;
  decErr.textContent = "";
  requireEl<HTMLElement>("copy-feedback").hidden = true;
  requireEl<HTMLElement>("decode-copy-feedback").hidden = true;
}

function switchTab(target: "encode" | "decode"): void {
  const isEncode = target === "encode";
  const tabEncode = requireEl<HTMLButtonElement>("tab-encode");
  const tabDecode = requireEl<HTMLButtonElement>("tab-decode");
  const panelEncode = requireEl<HTMLElement>("panel-encode");
  const panelDecode = requireEl<HTMLElement>("panel-decode");

  tabEncode.setAttribute("aria-selected", String(isEncode));
  tabEncode.tabIndex = isEncode ? 0 : -1;
  tabDecode.setAttribute("aria-selected", String(!isEncode));
  tabDecode.tabIndex = isEncode ? -1 : 0;

  panelEncode.hidden = !isEncode;
  panelDecode.hidden = isEncode;

  clearPassphrases();
  clearTransientErrors();
}

function updateCopyBodyButton(): void {
  const btn = document.getElementById(
    "btn-copy-body",
  ) as HTMLButtonElement | null;
  if (btn === null) {
    return;
  }
  if (state.encodeResult === null) {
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

function wipeDesk(): void {
  requireEl<HTMLTextAreaElement>("encode-plaintext").value = "";
  requireEl<HTMLSelectElement>("bucket-override").value = "";
  requireEl<HTMLTextAreaElement>("custom-cover-text").value = "";
  requireEl<HTMLTextAreaElement>("decode-text").value = "";
  requireEl<HTMLInputElement>("reveal-cadence").checked = false;
  clearPassphrases();
  clearTransientErrors();

  state.encodeResult = null;
  state.decodeResult = null;

  hideStamp(requireEl<HTMLElement>("encode-status-stamp"));
  hideStamp(requireEl<HTMLElement>("decode-status-stamp"));
  requireEl<HTMLElement>("encode-telemetry").hidden = true;
  requireEl<HTMLElement>("encode-toolbar").hidden = true;
  updateCopyBodyButton();
  requireEl<HTMLElement>("decode-metadata").hidden = true;
  requireEl<HTMLElement>("decode-toolbar").hidden = true;

  renderEncodePreview();
  const decPreview = requireEl<HTMLElement>("decode-preview");
  decPreview.classList.add("empty-state");
  decPreview.textContent =
    "Awaiting dispatch text and passphrase for verification.";

  updateByteBudget();
}

async function copyText(
  text: string,
  feedbackEl: HTMLElement,
  message = "Copied to clipboard.",
): Promise<void> {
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

function downloadBlob(
  filename: string,
  content: string,
  mimeType: string,
): void {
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

function wirePasswordToggle(inputId: string, btnId: string): void {
  const input = requireEl<HTMLInputElement>(inputId);
  const btn = requireEl<HTMLButtonElement>(btnId);
  btn.addEventListener("click", () => {
    const revealing = input.type === "password";
    input.type = revealing ? "text" : "password";
    btn.textContent = revealing ? "Hide" : "Show";
  });
}

async function handleEncodeSubmit(
  event: Event,
  client: SebaldWorkerClient,
): Promise<void> {
  event.preventDefault();
  clearTransientErrors();

  const submitBtn = requireEl<HTMLButtonElement>("encode-submit");
  const errorEl = requireEl<HTMLElement>("encode-error");
  const statusStamp = requireEl<HTMLElement>("encode-status-stamp");
  const overrideRaw = requireEl<HTMLSelectElement>("bucket-override").value;
  const selectedFmt = state.formats.find(
    (fmt) => fmt.slug === state.selectedFormatSlug,
  );

  submitBtn.disabled = true;
  submitBtn.textContent = "Sealing...";
  try {
    const data = await client.encode({
      plaintext: requireEl<HTMLTextAreaElement>("encode-plaintext").value,
      passphrase: requireEl<HTMLInputElement>("encode-passphrase").value,
      carrierId: state.selectedFormatSlug,
      bucketOverride: overrideRaw !== "" ? Number(overrideRaw) : null,
      coverText:
        selectedFmt?.requires_cover_text === true
          ? requireEl<HTMLTextAreaElement>("custom-cover-text").value
          : null,
      allowWeakPassphrase: requireEl<HTMLInputElement>("allow-weak-passphrase")
        .checked,
    });

    state.encodeResult = data;
    const t = data.telemetry;
    requireEl<HTMLElement>("tele-protocol").textContent = t.protocol_hex;
    requireEl<HTMLElement>("tele-carrier").textContent =
      `${t.carrier_name} (${t.carrier_hex})`;
    requireEl<HTMLElement>("tele-bucket").textContent =
      `${t.bucket_name} (${t.bucket_size} B)`;
    requireEl<HTMLElement>("tele-slots").textContent =
      `${t.total_slots} (${t.preamble_slot_count} / ${t.payload_slot_count})`;
    requireEl<HTMLElement>("tele-words").textContent = String(t.total_tokens);
    requireEl<HTMLElement>("encode-telemetry").hidden = false;
    requireEl<HTMLElement>("encode-toolbar").hidden = false;
    updateCopyBodyButton();
    setStamp(statusStamp, "DISPATCH SEALED", "stamp-sealed");
    renderEncodePreview();
  } catch (err: unknown) {
    state.encodeResult = null;
    requireEl<HTMLElement>("encode-telemetry").hidden = true;
    requireEl<HTMLElement>("encode-toolbar").hidden = true;
    updateCopyBodyButton();
    renderEncodePreview();

    if (err instanceof WeakPassphraseError) {
      errorEl.textContent = err.message;
      errorEl.hidden = false;
      setStamp(statusStamp, "WEAK PASSPHRASE", "stamp-budget");
    } else if (err instanceof BudgetError) {
      errorEl.textContent = err.message;
      errorEl.hidden = false;
      setStamp(statusStamp, "BUDGET EXCEEDED", "stamp-budget");
    } else if (err instanceof ConfigError) {
      errorEl.textContent = err.message;
      errorEl.hidden = false;
      setStamp(statusStamp, "CONFIGURATION ERROR", "stamp-budget");
    } else {
      errorEl.textContent = "Unable to seal dispatch.";
      errorEl.hidden = false;
      setStamp(statusStamp, "CONFIGURATION ERROR", "stamp-failed");
    }
  } finally {
    submitBtn.textContent = "Seal Dispatch";
    updatePassphraseStrength();
  }
}

async function handleDecodeSubmit(
  event: Event,
  client: SebaldWorkerClient,
): Promise<void> {
  event.preventDefault();
  clearTransientErrors();

  const submitBtn = requireEl<HTMLButtonElement>("decode-submit");
  const errorEl = requireEl<HTMLElement>("decode-error");
  const statusStamp = requireEl<HTMLElement>("decode-status-stamp");
  const preview = requireEl<HTMLElement>("decode-preview");

  submitBtn.disabled = true;
  submitBtn.textContent = "Verifying...";
  try {
    const data = await client.decode({
      dispatchText: requireEl<HTMLTextAreaElement>("decode-text").value,
      passphrase: requireEl<HTMLInputElement>("decode-passphrase").value,
    });

    state.decodeResult = data;
    const m = data.metadata;
    requireEl<HTMLElement>("dec-tele-protocol").textContent = m.protocol_hex;
    requireEl<HTMLElement>("dec-tele-carrier").textContent =
      `${m.carrier_name} (${m.carrier_hex})`;
    requireEl<HTMLElement>("dec-tele-bucket").textContent =
      `${m.bucket_name} (${m.bucket_size} B)`;
    requireEl<HTMLElement>("decode-metadata").hidden = false;
    requireEl<HTMLElement>("decode-toolbar").hidden = false;
    preview.classList.remove("empty-state");
    preview.textContent = data.plaintext;
    setStamp(statusStamp, "FILED", "stamp-filed");
  } catch {
    state.decodeResult = null;
    requireEl<HTMLElement>("decode-metadata").hidden = true;
    requireEl<HTMLElement>("decode-toolbar").hidden = true;
    preview.classList.add("empty-state");
    preview.textContent = "Verification failed. No plaintext released.";
    errorEl.textContent = VERIFICATION_FAILED_MESSAGE;
    errorEl.hidden = false;
    setStamp(statusStamp, "VERIFICATION FAILED", "stamp-failed");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Verify & Decode";
  }
}

async function init(): Promise<void> {
  loadTheme();

  const client = new SebaldWorkerClient();
  window.addEventListener("pagehide", () => {
    client.dispose();
  });

  requireEl<HTMLElement>("app-version").textContent = `v${CLIENT_VERSION}`;

  requireEl<HTMLButtonElement>("theme-toggle").addEventListener(
    "click",
    toggleTheme,
  );
  requireEl<HTMLButtonElement>("wipe-desk").addEventListener("click", wipeDesk);
  requireEl<HTMLButtonElement>("tab-encode").addEventListener("click", () =>
    switchTab("encode"),
  );
  requireEl<HTMLButtonElement>("tab-decode").addEventListener("click", () =>
    switchTab("decode"),
  );
  requireEl<HTMLTextAreaElement>("encode-plaintext").addEventListener(
    "input",
    updateByteBudget,
  );
  requireEl<HTMLInputElement>("encode-passphrase").addEventListener(
    "input",
    updatePassphraseStrength,
  );
  requireEl<HTMLInputElement>("allow-weak-passphrase").addEventListener(
    "change",
    updatePassphraseStrength,
  );
  requireEl<HTMLSelectElement>("bucket-override").addEventListener(
    "change",
    updateByteBudget,
  );
  requireEl<HTMLTextAreaElement>("custom-cover-text").addEventListener(
    "input",
    updateCoverBudget,
  );
  requireEl<HTMLInputElement>("reveal-cadence").addEventListener(
    "change",
    renderEncodePreview,
  );
  requireEl<HTMLFormElement>("encode-form").addEventListener(
    "submit",
    (event) => {
      void handleEncodeSubmit(event, client);
    },
  );
  requireEl<HTMLFormElement>("decode-form").addEventListener(
    "submit",
    (event) => {
      void handleDecodeSubmit(event, client);
    },
  );

  wirePasswordToggle("encode-passphrase", "toggle-encode-passphrase");
  wirePasswordToggle("decode-passphrase", "toggle-decode-passphrase");

  requireEl<HTMLButtonElement>("btn-copy-dispatch").addEventListener(
    "click",
    () => {
      if (state.encodeResult !== null) {
        void copyText(
          state.encodeResult.dispatch_text,
          requireEl<HTMLElement>("copy-feedback"),
        );
      }
    },
  );
  requireEl<HTMLButtonElement>("btn-copy-body").addEventListener("click", () => {
    if (state.encodeResult === null) {
      return;
    }
    const extracted = extractDispatchBody(state.encodeResult.dispatch_text);
    if (extracted.framed) {
      void copyText(
        extracted.body,
        requireEl<HTMLElement>("copy-feedback"),
        "Body copied to clipboard (chrome and markers stripped).",
      );
    }
  });
  requireEl<HTMLButtonElement>("btn-download-txt").addEventListener(
    "click",
    () => {
      if (state.encodeResult !== null) {
        downloadBlob(
          "vfd-dispatch.txt",
          `${state.encodeResult.dispatch_text}\n`,
          "text/plain;charset=utf-8",
        );
      }
    },
  );
  requireEl<HTMLButtonElement>("btn-download-md").addEventListener(
    "click",
    () => {
      if (state.encodeResult !== null) {
        downloadBlob(
          "vfd-dispatch.md",
          buildMarkdownExport(state.encodeResult),
          "text/markdown;charset=utf-8",
        );
      }
    },
  );
  requireEl<HTMLButtonElement>("btn-download-html").addEventListener(
    "click",
    () => {
      if (state.encodeResult !== null) {
        downloadBlob(
          "vfd-dispatch-folio.html",
          buildPrintableHtml(state.encodeResult),
          "text/html;charset=utf-8",
        );
      }
    },
  );
  requireEl<HTMLButtonElement>("btn-copy-plaintext").addEventListener(
    "click",
    () => {
      if (state.decodeResult !== null) {
        void copyText(
          state.decodeResult.plaintext,
          requireEl<HTMLElement>("decode-copy-feedback"),
        );
      }
    },
  );

  try {
    const [fmtData, capData] = await Promise.all([
      client.listFormats(),
      client.capacity(),
    ]);
    state.formats = fmtData.formats;
    renderFormats();
    selectFormat(state.selectedFormatSlug);

    state.capacity = capData.tiers;
    renderCapacityTable();
  } catch {
    const errEl = requireEl<HTMLElement>("encode-error");
    errEl.textContent = "Unable to initialize catalog from local Web Worker.";
    errEl.hidden = false;
  }

  updateByteBudget();
}

if (typeof document !== "undefined") {
  void init();
}

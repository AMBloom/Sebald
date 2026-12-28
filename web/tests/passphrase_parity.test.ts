import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

import {
  type PassphraseAssessment,
  WEAK_SCORE_THRESHOLD,
  estimatePassphraseStrength,
} from "../src/core/passphrase";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pythonBin = path.resolve(__dirname, "../../.venv/bin/python");
const appJsPath = path.resolve(__dirname, "../../src/sebald_web/static/app.js");

const CORPUS: readonly string[] = [
  "",
  "   \t\n  ",
  "a",
  "short",
  "password123",
  "correct horse",
  "correct horse battery staple",
  "sebald2026",
  "alpha beta gamma",
  "abcd1234efgh",
  "dcba9876ijkl",
  "qwer-asdf-zxcv",
  "winter2024!",
  "aaaabbbbccccdddd",
  "abcabcabcabc",
  "🔐🔐🔐🔐",
  "🔐🌙-harbor-lantern-cedar",
  "harbor lantern cedar quill",
  "harbor-lantern-shadow-compass",
  "harbor-lantern-cedar-ink",
  "K9!vQ2#mZ7&rL4@x",
  "Vesper-7-Harbor-Quill-9!",
  "ridge-observatory-beacon-key",
  "harbor-lantern-sentinel-bell",
  "ULTRA_VESPER_LANTERN_9142",
  "café-naïve-résumé-folio",
  "日-月-火-水-archive-desk",
  "alpha beta gamma delta",
  "ab cd ef gh ij kl mn op",
];

function loadAppJsEstimator(): (pw: string) => PassphraseAssessment {
  const source = fs.readFileSync(appJsPath, "utf-8");
  const start = source.indexOf("// BEGIN_PASSPHRASE_ESTIMATOR");
  const end = source.indexOf("// END_PASSPHRASE_ESTIMATOR");
  expect(start, "Missing BEGIN_PASSPHRASE_ESTIMATOR marker in app.js").toBeGreaterThan(-1);
  expect(end, "Missing END_PASSPHRASE_ESTIMATOR marker in app.js").toBeGreaterThan(start);
  const snippet = source.slice(start, end);
  const context = vm.createContext({ textEncoder: new TextEncoder(), Set, Math, Number, Array });
  vm.runInContext(snippet, context);
  const fn = context.estimatePassphraseStrength as (pw: string) => PassphraseAssessment;
  expect(typeof fn).toBe("function");
  return fn;
}

describe("Python <-> TypeScript <-> app.js Passphrase Estimator Parity", () => {
  it("produces identical tier, label, isWeak, and guidance across the full corpus", () => {
    const pyScript = [
      "import json, sys",
      "from sebald_core.passphrase import WEAK_SCORE_THRESHOLD, estimate_passphrase_strength",
      "corpus = json.loads(sys.stdin.read())",
      "out = []",
      "for pw in corpus:",
      "    a = estimate_passphrase_strength(pw)",
      "    out.append({'tier': a.tier, 'label': a.label, 'isWeak': a.is_weak, 'guidance': list(a.guidance)})",
      "sys.stdout.write(json.dumps({'threshold': WEAK_SCORE_THRESHOLD, 'results': out}))",
    ].join("\n");

    const raw = execFileSync(pythonBin, ["-c", pyScript], {
      input: JSON.stringify(CORPUS),
      encoding: "utf-8",
    });
    const parsed = JSON.parse(raw) as {
      threshold: number;
      results: PassphraseAssessment[];
    };

    expect(parsed.threshold).toBe(WEAK_SCORE_THRESHOLD);
    const appJsEstimate = loadAppJsEstimator();

    for (let i = 0; i < CORPUS.length; i += 1) {
      const pw = CORPUS[i]!;
      const pyRes = parsed.results[i]!;
      const tsRes = estimatePassphraseStrength(pw);
      const jsRes = appJsEstimate(pw);

      expect(tsRes, `TS mismatch for ${JSON.stringify(pw)}`).toEqual(pyRes);
      expect(jsRes, `app.js mismatch for ${JSON.stringify(pw)}`).toEqual(pyRes);
    }
  });
});

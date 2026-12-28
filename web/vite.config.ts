import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");
const lexiconPath = path.resolve(
  repoRoot,
  "src/sebald_core/data/lexicon_v1.txt",
);
const lexiconV2Path = path.resolve(
  repoRoot,
  "src/sebald_core/data/lexicon_v2_nouns.txt",
);

const stripLegalCommentsPlugin = () => ({
  name: "sebald-strip-legal-comments",
  apply: "build" as const,
  generateBundle(
    _options: unknown,
    bundle: Record<string, { type: string; fileName: string; code?: string }>,
  ) {
    for (const item of Object.values(bundle)) {
      if (
        item.type === "chunk" &&
        item.fileName.endsWith(".js") &&
        typeof item.code === "string"
      ) {
        item.code = item.code.replace(/\/\*![\s\S]*?\*\/\s*/g, "");
      }
    }
  },
});

const lexiconRawPlugin = () => ({
  name: "sebald-lexicon-raw",
  resolveId(id: string) {
    if (id === "@sebald/lexicon_v1.txt?raw") {
      return "\0sebald-lexicon-v1-raw";
    }
    if (id === "@sebald/lexicon_v2_nouns.txt?raw") {
      return "\0sebald-lexicon-v2-raw";
    }
    return null;
  },
  load(id: string) {
    if (id === "\0sebald-lexicon-v1-raw") {
      const text = fs.readFileSync(lexiconPath, "utf-8");
      return `export default ${JSON.stringify(text)};`;
    }
    if (id === "\0sebald-lexicon-v2-raw") {
      const text = fs.readFileSync(lexiconV2Path, "utf-8");
      return `export default ${JSON.stringify(text)};`;
    }
    return null;
  },
});

export default defineConfig({
  plugins: [lexiconRawPlugin(), stripLegalCommentsPlugin()],
  server: {
    host: "127.0.0.1",
    fs: {
      allow: [repoRoot],
    },
  },
  preview: {
    host: "127.0.0.1",
  },
  build: {
    modulePreload: {
      polyfill: false,
    },
  },
  worker: {
    format: "es",
    plugins: () => [lexiconRawPlugin(), stripLegalCommentsPlugin()],
  },
  test: {
    environment: "node",
    testTimeout: 30000,
  },
});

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

export default defineConfig({
  plugins: [
    {
      name: "sebald-lexicon-raw",
      resolveId(id) {
        if (id === "@sebald/lexicon_v1.txt?raw") {
          return "\0sebald-lexicon-raw";
        }
        return null;
      },
      load(id) {
        if (id === "\0sebald-lexicon-raw") {
          const text = fs.readFileSync(lexiconPath, "utf-8");
          return `export default ${JSON.stringify(text)};`;
        }
        return null;
      },
    },
  ],
  server: {
    host: "127.0.0.1",
    fs: {
      allow: [repoRoot],
    },
  },
  worker: {
    format: "es",
  },
  test: {
    environment: "node",
    testTimeout: 30000,
  },
});

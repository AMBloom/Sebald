/**
 * Sebald 2.0 (v1.1.0-alpha.0) — Minimal Sprint 5 entry point.
 * Full Dispatch Desk UI will be wired in Sprint 6.
 */
import { PROTOCOL_VERSION, LEXICON_V1_SHA256 } from "./core/index";
import { SebaldWorkerClient } from "./worker/client";

export const CLIENT_VERSION = "1.1.0-alpha.0";
export { PROTOCOL_VERSION, LEXICON_V1_SHA256, SebaldWorkerClient };

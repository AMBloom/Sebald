/**
 * Pure request handler for the Sebald 2.0 Web Worker.
 *
 * Guarantees zero secret logging and unified ``"Verification failed."`` error
 * serialization matching Python ``sebald_web/app.py``.
 */

import {
  type Carrier,
  encodeWithCarrier,
  getCarrier,
  listCarriers,
  resolveCarrier,
} from "../carriers/index";
import { MAX_PLAINTEXT_BYTES, validatePassphrase } from "../core/crypto";
import {
  BudgetError,
  ConfigError,
  SebaldVerificationError,
  VERIFICATION_FAILED_MESSAGE,
  WeakPassphraseError,
} from "../core/errors";
import { estimatePassphraseStrength } from "../core/passphrase";
import {
  capacityTable,
  computeHighlightSpans,
  decodeDispatch,
} from "../core/stego";
import type {
  SerializedCarrierInfo,
  SerializedError,
  WorkerRequest,
  WorkerResponse,
} from "./protocol";

const _TIER_NAME_BY_SIZE: Readonly<Record<number, string>> = Object.freeze({
  32: "Micro",
  64: "Standard",
  128: "Extended",
  256: "Maximum",
});

function _serializeCarrier(carrier: Carrier): SerializedCarrierInfo {
  const info = carrier.info;
  return {
    carrier_id: info.carrierId,
    carrier_hex: `0x${info.carrierId.toString(16).padStart(2, "0")}`,
    slug: info.slug,
    name: info.name,
    description: info.description,
    aesthetic_tags: [...info.aestheticTags],
    requires_cover_text: info.requiresCoverText,
  };
}

function _resolveCarrierInput(carrierId: number | string): Carrier {
  if (typeof carrierId === "number") {
    return getCarrier(carrierId);
  }
  if (typeof carrierId === "string") {
    return resolveCarrier(carrierId);
  }
  throw new ConfigError("Invalid carrier_id.");
}

function _serializeError(err: unknown, mode: "encode" | "decode" | "other"): SerializedError {
  if (mode === "decode") {
    if (err instanceof SebaldVerificationError || err instanceof ConfigError) {
      return {
        code: "VERIFICATION_FAILED",
        message: VERIFICATION_FAILED_MESSAGE,
      };
    }
  } else if (err instanceof SebaldVerificationError) {
    return {
      code: "VERIFICATION_FAILED",
      message: VERIFICATION_FAILED_MESSAGE,
    };
  }

  if (err instanceof WeakPassphraseError) {
    return { code: "WEAK_PASSPHRASE", message: err.message };
  }
  if (err instanceof BudgetError) {
    return { code: "BUDGET_EXCEEDED", message: err.message };
  }
  if (err instanceof ConfigError) {
    return { code: "CONFIGURATION_ERROR", message: err.message };
  }
  return { code: "INTERNAL_ERROR", message: "Internal dispatch error." };
}

/** Execute a typed Sebald 2.0 worker request without touching global state. */
export async function handleWorkerRequest(
  request: WorkerRequest,
): Promise<WorkerResponse> {
  try {
    switch (request.type) {
      case "listFormats": {
        return {
          id: request.id,
          type: "listFormats",
          ok: true,
          result: {
            formats: listCarriers().map(_serializeCarrier),
          },
        };
      }
      case "capacity": {
        return {
          id: request.id,
          type: "capacity",
          ok: true,
          result: {
            tiers: capacityTable(),
          },
        };
      }
      case "encode": {
        const {
          plaintext,
          passphrase,
          carrierId,
          bucketOverride,
          coverText,
          allowWeakPassphrase,
        } = request.payload;
        const carrier = _resolveCarrierInput(carrierId);

        let resolvedCover: string | null = null;
        if (carrier.info.requiresCoverText) {
          if (
            coverText === undefined ||
            coverText === null ||
            coverText.trim() === ""
          ) {
            throw new ConfigError("Custom cover mode (0xFE) requires cover text.");
          }
          resolvedCover = coverText;
        } else if (
          coverText !== undefined &&
          coverText !== null &&
          coverText !== ""
        ) {
          throw new ConfigError(
            `Format '${carrier.info.slug}' (0x${carrier.info.carrierId.toString(16).padStart(2, "0")}) does not accept cover text.`,
          );
        }

        validatePassphrase(passphrase);
        const plaintextLen = new TextEncoder().encode(plaintext).length;
        if (plaintextLen > MAX_PLAINTEXT_BYTES) {
          throw new BudgetError(
            `Plaintext length (${plaintextLen} bytes) exceeds maximum ${MAX_PLAINTEXT_BYTES} UTF-8 bytes.`,
          );
        }

        const assessment = estimatePassphraseStrength(passphrase);
        if (assessment.isWeak && allowWeakPassphrase !== true) {
          throw new WeakPassphraseError();
        }

        const result = await encodeWithCarrier(plaintext, passphrase, {
          carrierId: carrier.info.carrierId,
          coverText: resolvedCover,
          bucketOverride: bucketOverride ?? null,
        });

        const highlights = computeHighlightSpans(
          result.dispatchText,
          result.preamblePositions,
          result.payloadPositions,
        );

        return {
          id: request.id,
          type: "encode",
          ok: true,
          result: {
            dispatch_text: result.dispatchText,
            telemetry: {
              protocol_version: result.version,
              protocol_hex: `0x${result.version.toString(16).padStart(2, "0")}`,
              bucket_size: result.bucketSize,
              bucket_name: _TIER_NAME_BY_SIZE[result.bucketSize] ?? "Unknown",
              carrier_id: result.carrierId,
              carrier_hex: `0x${result.carrierId.toString(16).padStart(2, "0")}`,
              carrier_slug: carrier.info.slug,
              carrier_name: carrier.info.name,
              preamble_slot_count: result.preamblePositions.length,
              payload_slot_count: result.payloadPositions.length,
              total_slots:
                result.preamblePositions.length + result.payloadPositions.length,
              total_tokens: result.totalTokens,
            },
            slot_map: {
              preamble_positions: [...result.preamblePositions],
              payload_positions: [...result.payloadPositions],
              highlight_spans: highlights,
            },
          },
        };
      }
      case "decode": {
        const decoded = await decodeDispatch(
          request.payload.dispatchText,
          request.payload.passphrase,
        );
        const cid = decoded.preamble.carrierId;
        const carrier = getCarrier(cid);
        return {
          id: request.id,
          type: "decode",
          ok: true,
          result: {
            plaintext: decoded.plaintext,
            metadata: {
              protocol_version: decoded.preamble.version,
              protocol_hex: `0x${decoded.preamble.version.toString(16).padStart(2, "0")}`,
              carrier_id: cid,
              carrier_hex: `0x${cid.toString(16).padStart(2, "0")}`,
              carrier_slug: carrier.info.slug,
              carrier_name: carrier.info.name,
              bucket_size: decoded.bucketSize,
              bucket_name: _TIER_NAME_BY_SIZE[decoded.bucketSize] ?? "Unknown",
            },
          },
        };
      }
    }
  } catch (err) {
    const mode =
      request.type === "decode"
        ? "decode"
        : request.type === "encode"
          ? "encode"
          : "other";
    return {
      id: request.id,
      type: request.type,
      ok: false,
      error: _serializeError(err, mode),
    };
  }
}

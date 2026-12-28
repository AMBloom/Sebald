/** Typed message protocol for the Sebald 2.0 Web Worker. */

import type { CapacityTier, HighlightSpan } from "../core/stego";

export type SerializedErrorCode =
  | "VERIFICATION_FAILED"
  | "BUDGET_EXCEEDED"
  | "CONFIGURATION_ERROR"
  | "WEAK_PASSPHRASE"
  | "INTERNAL_ERROR";

export interface SerializedError {
  readonly code: SerializedErrorCode;
  readonly message: string;
}

export interface SerializedCarrierInfo {
  readonly carrier_id: number;
  readonly carrier_hex: string;
  readonly slug: string;
  readonly name: string;
  readonly description: string;
  readonly aesthetic_tags: readonly string[];
  readonly requires_cover_text: boolean;
}

export interface EncodePayload {
  readonly plaintext: string;
  readonly passphrase: string;
  readonly carrierId: number | string;
  readonly bucketOverride?: number | null;
  readonly coverText?: string | null;
  readonly allowWeakPassphrase?: boolean;
}

export interface DecodePayload {
  readonly dispatchText: string;
  readonly passphrase: string;
}

export interface EncodeResultPayload {
  readonly dispatch_text: string;
  readonly telemetry: {
    readonly protocol_version: number;
    readonly protocol_hex: string;
    readonly bucket_size: number;
    readonly bucket_name: string;
    readonly carrier_id: number;
    readonly carrier_hex: string;
    readonly carrier_slug: string;
    readonly carrier_name: string;
    readonly preamble_slot_count: number;
    readonly payload_slot_count: number;
    readonly total_slots: number;
    readonly total_tokens: number;
  };
  readonly slot_map: {
    readonly preamble_positions: readonly number[];
    readonly payload_positions: readonly number[];
    readonly highlight_spans: readonly HighlightSpan[];
  };
}

export interface DecodeResultPayload {
  readonly plaintext: string;
  readonly metadata: {
    readonly protocol_version: number;
    readonly protocol_hex: string;
    readonly carrier_id: number;
    readonly carrier_hex: string;
    readonly carrier_slug: string;
    readonly carrier_name: string;
    readonly bucket_size: number;
    readonly bucket_name: string;
  };
}

export interface FormatsResultPayload {
  readonly formats: readonly SerializedCarrierInfo[];
}

export interface CapacityResultPayload {
  readonly tiers: readonly CapacityTier[];
}

export type WorkerRequest =
  | { readonly id: number; readonly type: "encode"; readonly payload: EncodePayload }
  | { readonly id: number; readonly type: "decode"; readonly payload: DecodePayload }
  | { readonly id: number; readonly type: "listFormats" }
  | { readonly id: number; readonly type: "capacity" };

export type WorkerResponse =
  | { readonly id: number; readonly type: "encode"; readonly ok: true; readonly result: EncodeResultPayload }
  | { readonly id: number; readonly type: "decode"; readonly ok: true; readonly result: DecodeResultPayload }
  | { readonly id: number; readonly type: "listFormats"; readonly ok: true; readonly result: FormatsResultPayload }
  | { readonly id: number; readonly type: "capacity"; readonly ok: true; readonly result: CapacityResultPayload }
  | { readonly id: number; readonly type: WorkerRequest["type"]; readonly ok: false; readonly error: SerializedError };

/** Sebald 2.0 media-format carrier registry and dispatch helpers (V.F.D.). */

import {
  CARRIER_NEUTRAL_PROSE,
  PROTOCOL_VERSION_V1,
  PROTOCOL_VERSION_V2,
  defaultVersionForCarrier,
} from "../core/crypto";
import { ConfigError } from "../core/errors";
import {
  type FillerRng,
  renderNeutralProse,
  renderNeutralProseV2,
} from "../core/filler";
import { loadLexiconV2 } from "../core/lexicon";
import { type EncodeResult, encodeDispatch } from "../core/stego";
import { type Carrier, type CarrierInfo } from "./base";
import { CorrespondenceCarrier } from "./correspondence";
import { CulinaryCarrier } from "./culinary";
import { CustomCoverCarrier } from "./custom";
import { FieldLogCarrier } from "./field_log";
import { ManifestCarrier } from "./manifest";
import { PlaybillCarrier } from "./playbill";

export type { Carrier, CarrierInfo };

/** Sprint 1 default unframed neutral archival prose carrier (``0x00``). */
export class NeutralProseCarrier implements Carrier {
  readonly info: CarrierInfo = Object.freeze({
    carrierId: CARRIER_NEUTRAL_PROSE,
    slug: "neutral",
    name: "Neutral Archival Prose",
    description:
      "Unframed baseline archival paragraphs (no boundary markers).",
    aestheticTags: Object.freeze(["neutral", "baseline", "unframed"]),
    requiresCoverText: false,
    protocolVersion: PROTOCOL_VERSION_V2,
  });

  render(
    slotMap: ReadonlyMap<number, string>,
    options?: {
      coverText?: string | null;
      rng?: FillerRng;
      version?: number;
      decoyNouns?: readonly string[];
    },
  ): string {
    const version = options?.version ?? PROTOCOL_VERSION_V2;
    if (version === PROTOCOL_VERSION_V1) {
      return renderNeutralProse(slotMap, options?.rng);
    }
    if (options?.decoyNouns === undefined) {
      throw new ConfigError(
        "Neutral prose v2 rendering requires preloaded decoyNouns from lexicon_v2_nouns.",
      );
    }
    return renderNeutralProseV2(slotMap, options.decoyNouns, options.rng);
  }
}

const _REGISTERED_CARRIERS: readonly Carrier[] = Object.freeze([
  new NeutralProseCarrier(),
  new CorrespondenceCarrier(),
  new FieldLogCarrier(),
  new PlaybillCarrier(),
  new CulinaryCarrier(),
  new ManifestCarrier(),
  new CustomCoverCarrier(),
]);

export const CARRIERS_BY_ID: ReadonlyMap<number, Carrier> = new Map(
  _REGISTERED_CARRIERS.map((carrier) => [carrier.info.carrierId, carrier]),
);

export const CARRIERS_BY_SLUG: ReadonlyMap<string, Carrier> = new Map(
  _REGISTERED_CARRIERS.map((carrier) => [carrier.info.slug, carrier]),
);

/** Return all registered carriers in canonical display order. */
export function listCarriers(): readonly Carrier[] {
  return _REGISTERED_CARRIERS;
}

/** Return the registered carrier matching ``carrierId`` or throw ``ConfigError``. */
export function getCarrier(carrierId: number): Carrier {
  const carrier = CARRIERS_BY_ID.get(carrierId);
  if (carrier === undefined) {
    throw new ConfigError(
      `Unknown carrier_id: 0x${carrierId.toString(16).padStart(2, "0")}.`,
    );
  }
  return carrier;
}

/** Resolve a carrier by slug (case-insensitive) or hex ID (e.g., ``0x01``, ``0XFE``). */
export function resolveCarrier(selector: string): Carrier {
  const raw = selector.trim().toLowerCase();
  const bySlug = CARRIERS_BY_SLUG.get(raw);
  if (bySlug !== undefined) {
    return bySlug;
  }

  if (raw.startsWith("0x")) {
    const hexPart = raw.slice(2);
    if (/^[0-9a-f]+$/.test(hexPart)) {
      const cid = Number.parseInt(hexPart, 16);
      const byId = CARRIERS_BY_ID.get(cid);
      if (byId !== undefined) {
        return byId;
      }
    }
    throw new ConfigError(`Invalid carrier format selector: '${selector}'.`);
  }

  throw new ConfigError(`Unknown carrier format selector: '${selector}'.`);
}

/** Resolve carrier, validate cover-text rules, and encode a Sebald 2.0 dispatch. */
export async function encodeWithCarrier(
  plaintext: string,
  passphrase: string,
  options?: {
    formatSelector?: string;
    carrierId?: number;
    coverText?: string | null;
    bucketOverride?: number | null;
    version?: number;
    rng?: FillerRng;
  },
): Promise<EncodeResult> {
  const carrier =
    options?.carrierId !== undefined
      ? getCarrier(options.carrierId)
      : resolveCarrier(options?.formatSelector ?? "neutral");

  const coverText = options?.coverText ?? null;
  if (carrier.info.requiresCoverText && coverText === null) {
    throw new ConfigError(
      `Format '${carrier.info.slug}' (0x${carrier.info.carrierId.toString(16).padStart(2, "0")}) requires cover text.`,
    );
  }
  if (!carrier.info.requiresCoverText && coverText !== null) {
    throw new ConfigError(
      `Format '${carrier.info.slug}' (0x${carrier.info.carrierId.toString(16).padStart(2, "0")}) does not accept cover text.`,
    );
  }

  const resolvedVersion =
    options?.version ?? defaultVersionForCarrier(carrier.info.carrierId);
  if (
    resolvedVersion === PROTOCOL_VERSION_V2 &&
    carrier.info.requiresCoverText
  ) {
    throw new ConfigError(
      `Carrier 0x${carrier.info.carrierId.toString(16).padStart(2, "0")} is not permitted with wire version 0x21.`,
    );
  }
  const decoyNouns =
    resolvedVersion === PROTOCOL_VERSION_V2 ? await loadLexiconV2() : undefined;

  return encodeDispatch(plaintext, passphrase, {
    carrierId: carrier.info.carrierId,
    bucketOverride: options?.bucketOverride ?? null,
    version: resolvedVersion,
    renderer: (slotMap) =>
      carrier.render(slotMap, {
        coverText,
        version: resolvedVersion,
        ...(options?.rng !== undefined ? { rng: options.rng } : {}),
        ...(decoyNouns !== undefined ? { decoyNouns } : {}),
      }),
    ...(options?.rng !== undefined ? { rng: options.rng } : {}),
  });
}

export {
  CorrespondenceCarrier,
  CulinaryCarrier,
  CustomCoverCarrier,
  FieldLogCarrier,
  ManifestCarrier,
  PlaybillCarrier,
};

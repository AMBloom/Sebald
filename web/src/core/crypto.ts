/**
 * Cryptographic envelope, pre-KDF validation, and Web Crypto primitives.
 *
 * Uses native ``crypto.subtle`` and ``crypto.getRandomValues`` exclusively:
 * - HKDF-SHA256 for domain-separated 32-byte subkeys
 * - HMAC-SHA256 for stride sampling and lexicon permutation streams
 * - AES-256-GCM with the exact 19-byte binary preamble as Associated Data (AAD)
 */

import { BudgetError, ConfigError, SebaldVerificationError } from "./errors";
import { KDF_PROFILE_ARGON2ID_BASELINE, SALT_BYTES, kdfProvider } from "./kdf";

export { KDF_PROFILE_ARGON2ID_BASELINE, SALT_BYTES };

export const PROTOCOL_VERSION_V1 = 0x20;
export const PROTOCOL_VERSION_V2 = 0x21;
export const PROTOCOL_VERSION = PROTOCOL_VERSION_V2;
export const MODE_SYMMETRIC = 0;
export const MODE_HYBRID_PQC_RESERVED = 1;

export const BUCKET_SIZES: Readonly<Record<number, number>> = Object.freeze({
  0: 32,
  1: 64,
  2: 128,
  3: 256,
});

export const BUCKET_IDS_BY_SIZE: ReadonlyMap<number, number> = new Map<
  number,
  number
>([
  [32, 0],
  [64, 1],
  [128, 2],
  [256, 3],
]);

export const MAX_PLAINTEXT_BYTES = 256;

export const PREAMBLE_BYTES = 19;
export const NONCE_BYTES = 12;
export const TAG_BYTES = 16;
export const LENGTH_PREFIX_BYTES = 2;

export const CARRIER_NEUTRAL_PROSE = 0x00;
export const CARRIER_CORRESPONDENCE = 0x01;
export const CARRIER_FIELD_LOG = 0x02;
export const CARRIER_PLAYBILL = 0x03;
export const CARRIER_CULINARY = 0x04;
export const CARRIER_MANIFEST = 0x05;
export const CARRIER_CUSTOM_COVER = 0xfe;

export const ALLOWED_ENCODE_CARRIER_IDS: ReadonlySet<number> = new Set<number>([
  CARRIER_NEUTRAL_PROSE,
  CARRIER_CORRESPONDENCE,
  CARRIER_FIELD_LOG,
  CARRIER_PLAYBILL,
  CARRIER_CULINARY,
  CARRIER_MANIFEST,
  CARRIER_CUSTOM_COVER,
]);

export const ALLOWED_DECODE_CARRIER_IDS: ReadonlySet<number> =
  ALLOWED_ENCODE_CARRIER_IDS;

export const ALLOWED_V1_CARRIER_IDS: ReadonlySet<number> =
  ALLOWED_ENCODE_CARRIER_IDS;

export const ALLOWED_V2_CARRIER_IDS: ReadonlySet<number> = new Set<number>([
  CARRIER_NEUTRAL_PROSE,
  CARRIER_CORRESPONDENCE,
  CARRIER_FIELD_LOG,
  CARRIER_PLAYBILL,
  CARRIER_CULINARY,
  CARRIER_MANIFEST,
]);

/** Return the default wire protocol version for ``carrierId``. */
export function defaultVersionForCarrier(carrierId: number): number {
  if (!ALLOWED_ENCODE_CARRIER_IDS.has(carrierId)) {
    throw new ConfigError(
      `Unsupported carrier_id for encode: 0x${carrierId.toString(16).padStart(2, "0")}.`,
    );
  }
  if (carrierId === CARRIER_CUSTOM_COVER) {
    return PROTOCOL_VERSION_V1;
  }
  return PROTOCOL_VERSION_V2;
}

const _utf8Encoder = new TextEncoder();
const _utf8DecoderFatal = new TextDecoder("utf-8", { fatal: true });

export const HKDF_INFO_ENC = _utf8Encoder.encode("sebald-2.0/enc-key");
export const HKDF_INFO_STRIDE = _utf8Encoder.encode("sebald-2.0/stride-key");
export const HKDF_INFO_LEX_PERM = _utf8Encoder.encode(
  "sebald-2.0/lex-perm-key",
);

const _ZERO_HKDF_SALT = new Uint8Array(32);

/** Narrow/copy a Uint8Array to Uint8Array<ArrayBuffer> for strict Web Crypto typings. */
export function toBufferSource(bytes: Uint8Array): Uint8Array<ArrayBuffer> {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  return copy;
}

/** Validated 19-byte Sebald 2.0 binary preamble. */
export interface Preamble {
  readonly version: number;
  readonly mode: number;
  readonly kdfProfile: number;
  readonly reserved: number;
  readonly bucketId: number;
  readonly bucketSize: number;
  readonly carrierId: number;
  readonly salt: Uint8Array;
  readonly raw: Uint8Array;
}

/** Domain-separated 32-byte subkeys derived via HKDF-SHA256. */
export interface DerivedKeys {
  readonly encKey: Uint8Array;
  readonly strideKey: Uint8Array;
  readonly lexPermKey: Uint8Array;
}

/** In-memory encrypted envelope ready for steganographic embedding. */
export interface EncryptedEnvelope {
  readonly preamble: Preamble;
  readonly wireFrame: Uint8Array;
  readonly keys: DerivedKeys;
}

/** Verified decoded plaintext and authenticated header metadata. */
export interface DecodedPayload {
  readonly plaintext: string;
  readonly preamble: Preamble;
  readonly bucketSize: number;
}

/** Reject empty passphrases with ``ConfigError``. */
export function validatePassphrase(passphrase: string): void {
  if (typeof passphrase !== "string" || passphrase === "") {
    throw new ConfigError("Passphrase must not be empty.");
  }
}

/** Select the smallest fitting bucket tier or validate an explicit override. */
export function selectBucket(
  byteLen: number,
  bucketOverride?: number | null,
): readonly [bucketId: number, bucketSize: number] {
  if (byteLen < 0 || byteLen > MAX_PLAINTEXT_BYTES) {
    throw new BudgetError(
      `Plaintext length ${byteLen} bytes exceeds maximum of ${MAX_PLAINTEXT_BYTES} UTF-8 bytes.`,
    );
  }

  if (bucketOverride !== undefined && bucketOverride !== null) {
    const bid = BUCKET_IDS_BY_SIZE.get(bucketOverride);
    if (bid === undefined) {
      throw new BudgetError(
        `Invalid bucket size ${bucketOverride}; expected one of [32, 64, 128, 256].`,
      );
    }
    if (bucketOverride < byteLen) {
      throw new BudgetError(
        `Plaintext length ${byteLen} bytes does not fit in bucket size ${bucketOverride} bytes.`,
      );
    }
    return [bid, bucketOverride];
  }

  for (const bid of [0, 1, 2, 3]) {
    const size = BUCKET_SIZES[bid]!;
    if (byteLen <= size) {
      return [bid, size];
    }
  }

  throw new BudgetError(`Plaintext length ${byteLen} bytes exceeds maximum budget.`);
}

/** Pack ``header_flags`` byte: mode(1) | kdf_profile(3) | reserved(2) | bucket_id(2). */
export function packHeaderFlags(
  mode: number,
  kdfProfile: number,
  bucketId: number,
  reserved = 0,
): number {
  return (
    ((mode & 0x1) << 7) |
    ((kdfProfile & 0x7) << 4) |
    ((reserved & 0x3) << 2) |
    (bucketId & 0x3)
  );
}

/** Unpack ``header_flags`` into ``[mode, kdfProfile, reserved, bucketId]``. */
export function unpackHeaderFlags(
  flags: number,
): readonly [mode: number, kdfProfile: number, reserved: number, bucketId: number] {
  const mode = (flags >> 7) & 0x1;
  const kdfProfile = (flags >> 4) & 0x7;
  const reserved = (flags >> 2) & 0x3;
  const bucketId = flags & 0x3;
  return [mode, kdfProfile, reserved, bucketId];
}

/** Construct a validated 19-byte preamble with fresh CSPRNG salt by default. */
export function buildPreamble(
  bucketId: number,
  carrierId: number = CARRIER_NEUTRAL_PROSE,
  options?: { salt?: Uint8Array; version?: number },
): Preamble {
  const bucketSize = BUCKET_SIZES[bucketId];
  if (bucketSize === undefined) {
    throw new BudgetError(`Invalid bucket_id: ${bucketId}.`);
  }
  if (!ALLOWED_ENCODE_CARRIER_IDS.has(carrierId)) {
    throw new ConfigError(
      `Unsupported carrier_id for encode: 0x${carrierId.toString(16).padStart(2, "0")}.`,
    );
  }

  const resolvedVersion =
    options?.version ?? defaultVersionForCarrier(carrierId);
  if (
    resolvedVersion !== PROTOCOL_VERSION_V1 &&
    resolvedVersion !== PROTOCOL_VERSION_V2
  ) {
    throw new ConfigError(
      `Unsupported protocol version for encode: 0x${resolvedVersion.toString(16).padStart(2, "0")}.`,
    );
  }
  if (
    resolvedVersion === PROTOCOL_VERSION_V2 &&
    !ALLOWED_V2_CARRIER_IDS.has(carrierId)
  ) {
    throw new ConfigError(
      `Carrier 0x${carrierId.toString(16).padStart(2, "0")} is not permitted with wire version 0x${resolvedVersion.toString(16).padStart(2, "0")}.`,
    );
  }

  const resolvedSalt =
    options?.salt !== undefined
      ? new Uint8Array(options.salt)
      : crypto.getRandomValues(new Uint8Array(SALT_BYTES));
  if (resolvedSalt.byteLength !== SALT_BYTES) {
    throw new ConfigError(`Salt must be exactly ${SALT_BYTES} bytes.`);
  }

  const flags = packHeaderFlags(
    MODE_SYMMETRIC,
    KDF_PROFILE_ARGON2ID_BASELINE,
    bucketId,
    0,
  );
  const raw = new Uint8Array(PREAMBLE_BYTES);
  raw[0] = resolvedVersion;
  raw[1] = flags;
  raw[2] = carrierId;
  raw.set(resolvedSalt, 3);

  return {
    version: resolvedVersion,
    mode: MODE_SYMMETRIC,
    kdfProfile: KDF_PROFILE_ARGON2ID_BASELINE,
    reserved: 0,
    bucketId,
    bucketSize,
    carrierId,
    salt: resolvedSalt,
    raw,
  };
}

/**
 * Pre-KDF allowlist validator for the 19-byte preamble.
 *
 * MUST execute strictly before calling Argon2id so crafted headers cannot
 * trigger CPU/memory DoS or bypass allowlisted parameters.
 */
export function parseAndValidatePreamble(
  raw: Uint8Array,
  options?: {
    expectedVersion?: number;
    allowedCarriers?: ReadonlySet<number>;
  },
): Preamble {
  if (raw.byteLength !== PREAMBLE_BYTES) {
    throw new SebaldVerificationError();
  }

  const version = raw[0]!;
  const flags = raw[1]!;
  const carrierId = raw[2]!;
  const salt = raw.slice(3);
  const [mode, kdfProfile, reserved, bucketId] = unpackHeaderFlags(flags);
  const bucketSize = BUCKET_SIZES[bucketId];

  if (
    mode !== MODE_SYMMETRIC ||
    kdfProfile !== KDF_PROFILE_ARGON2ID_BASELINE ||
    reserved !== 0 ||
    bucketSize === undefined
  ) {
    throw new SebaldVerificationError();
  }

  if (options?.expectedVersion !== undefined) {
    const carriers =
      options.allowedCarriers ??
      (options.expectedVersion === PROTOCOL_VERSION_V2
        ? ALLOWED_V2_CARRIER_IDS
        : ALLOWED_V1_CARRIER_IDS);
    if (version !== options.expectedVersion || !carriers.has(carrierId)) {
      throw new SebaldVerificationError();
    }
  } else {
    const validV2 =
      version === PROTOCOL_VERSION_V2 && ALLOWED_V2_CARRIER_IDS.has(carrierId);
    const validV1 =
      version === PROTOCOL_VERSION_V1 && ALLOWED_V1_CARRIER_IDS.has(carrierId);
    if (!validV2 && !validV1) {
      throw new SebaldVerificationError();
    }
  }

  return {
    version,
    mode,
    kdfProfile,
    reserved,
    bucketId,
    bucketSize,
    carrierId,
    salt,
    raw: new Uint8Array(raw),
  };
}

/** Expand the 32-byte root key into three domain-separated HKDF-SHA256 subkeys. */
export async function expandSubkeys(rootKey: Uint8Array): Promise<DerivedKeys> {
  const baseKey = await crypto.subtle.importKey(
    "raw",
    toBufferSource(rootKey),
    "HKDF",
    false,
    ["deriveBits"],
  );

  const derive = async (info: Uint8Array): Promise<Uint8Array> => {
    const bits = await crypto.subtle.deriveBits(
      {
        name: "HKDF",
        hash: "SHA-256",
        salt: _ZERO_HKDF_SALT,
        info: toBufferSource(info),
      },
      baseKey,
      256,
    );
    return new Uint8Array(bits);
  };

  const [encKey, strideKey, lexPermKey] = await Promise.all([
    derive(HKDF_INFO_ENC),
    derive(HKDF_INFO_STRIDE),
    derive(HKDF_INFO_LEX_PERM),
  ]);

  return { encKey, strideKey, lexPermKey };
}

/** Import raw bytes as a non-extractable HMAC-SHA256 CryptoKey. */
export async function importHmacKey(keyBytes: Uint8Array): Promise<CryptoKey> {
  return crypto.subtle.importKey(
    "raw",
    toBufferSource(keyBytes),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
}

/** Compute HMAC-SHA256 with a pre-imported CryptoKey. */
export async function hmacSha256WithKey(
  cryptoKey: CryptoKey,
  message: Uint8Array,
): Promise<Uint8Array> {
  const sig = await crypto.subtle.sign("HMAC", cryptoKey, toBufferSource(message));
  return new Uint8Array(sig);
}

/** Compute HMAC-SHA256 using Web Crypto. */
export async function hmacSha256(
  keyBytes: Uint8Array,
  message: Uint8Array,
): Promise<Uint8Array> {
  const cryptoKey = await importHmacKey(keyBytes);
  return hmacSha256WithKey(cryptoKey, message);
}

/** Return ciphertext wire-frame byte length: nonce(12) + ct(2+B) + tag(16) = B + 30. */
export function wireFrameSize(bucketSize: number): number {
  return bucketSize + NONCE_BYTES + LENGTH_PREFIX_BYTES + TAG_BYTES;
}

/** Encrypt UTF-8 plaintext into an authenticated Sebald 2.0 envelope. */
export async function encryptEnvelope(
  plaintext: string,
  passphrase: string,
  options?: { carrierId?: number; bucketOverride?: number | null; version?: number },
): Promise<EncryptedEnvelope> {
  validatePassphrase(passphrase);

  const encoded = _utf8Encoder.encode(plaintext);
  const [bucketId, bucketSize] = selectBucket(
    encoded.byteLength,
    options?.bucketOverride,
  );
  const carrierId = options?.carrierId ?? CARRIER_NEUTRAL_PROSE;
  const preamble = buildPreamble(
    bucketId,
    carrierId,
    options?.version !== undefined ? { version: options.version } : undefined,
  );

  const rootKey = await kdfProvider.deriveRootKey(
    passphrase,
    preamble.salt,
    preamble.kdfProfile,
  );
  const keys = await expandSubkeys(rootKey);

  const inner = new Uint8Array(LENGTH_PREFIX_BYTES + bucketSize);
  const innerView = new DataView(inner.buffer, inner.byteOffset, inner.byteLength);
  innerView.setUint16(0, encoded.byteLength, false);
  inner.set(encoded, LENGTH_PREFIX_BYTES);

  const nonce = crypto.getRandomValues(new Uint8Array(NONCE_BYTES));
  const aesKey = await crypto.subtle.importKey(
    "raw",
    toBufferSource(keys.encKey),
    { name: "AES-GCM" },
    false,
    ["encrypt"],
  );
  const ctAndTag = new Uint8Array(
    await crypto.subtle.encrypt(
      {
        name: "AES-GCM",
        iv: toBufferSource(nonce),
        additionalData: toBufferSource(preamble.raw),
        tagLength: 128,
      },
      aesKey,
      toBufferSource(inner),
    ),
  );

  const wireFrame = new Uint8Array(NONCE_BYTES + ctAndTag.byteLength);
  wireFrame.set(nonce, 0);
  wireFrame.set(ctAndTag, NONCE_BYTES);

  return { preamble, wireFrame, keys };
}

/**
 * Authenticate and decrypt a Sebald 2.0 wire frame.
 *
 * Any tag mismatch, length error, non-zero padding byte, or UTF-8 error
 * throws ``SebaldVerificationError("Verification failed.")``.
 */
export async function decryptFrame(
  preamble: Preamble,
  wireFrame: Uint8Array,
  encKey: Uint8Array,
): Promise<DecodedPayload> {
  const bucketSize = preamble.bucketSize;
  const expectedLen = wireFrameSize(bucketSize);
  if (wireFrame.byteLength !== expectedLen) {
    throw new SebaldVerificationError();
  }

  const nonce = wireFrame.subarray(0, NONCE_BYTES);
  const ctAndTag = wireFrame.subarray(NONCE_BYTES);

  let inner: Uint8Array;
  try {
    const aesKey = await crypto.subtle.importKey(
      "raw",
      toBufferSource(encKey),
      { name: "AES-GCM" },
      false,
      ["decrypt"],
    );
    const plainBuf = await crypto.subtle.decrypt(
      {
        name: "AES-GCM",
        iv: toBufferSource(nonce),
        additionalData: toBufferSource(preamble.raw),
        tagLength: 128,
      },
      aesKey,
      toBufferSource(ctAndTag),
    );
    inner = new Uint8Array(plainBuf);
  } catch {
    throw new SebaldVerificationError();
  }

  if (inner.byteLength !== LENGTH_PREFIX_BYTES + bucketSize) {
    throw new SebaldVerificationError();
  }

  const innerView = new DataView(inner.buffer, inner.byteOffset, inner.byteLength);
  const msgLen = innerView.getUint16(0, false);
  if (msgLen > bucketSize) {
    throw new SebaldVerificationError();
  }

  const msgEnd = LENGTH_PREFIX_BYTES + msgLen;
  for (let i = msgEnd; i < inner.byteLength; i++) {
    if (inner[i] !== 0) {
      throw new SebaldVerificationError();
    }
  }

  let plaintext: string;
  try {
    plaintext = _utf8DecoderFatal.decode(
      inner.subarray(LENGTH_PREFIX_BYTES, msgEnd),
    );
  } catch {
    throw new SebaldVerificationError();
  }

  return { plaintext, preamble, bucketSize };
}

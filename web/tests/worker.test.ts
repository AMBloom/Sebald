import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  BudgetError,
  ConfigError,
  SebaldError,
  SebaldVerificationError,
  VERIFICATION_FAILED_MESSAGE,
  WeakPassphraseError,
} from "../src/core/errors";
import { SebaldWorkerClient, type WorkerLike } from "../src/worker/client";
import { handleWorkerRequest } from "../src/worker/handler";
import type { WorkerRequest, WorkerResponse } from "../src/worker/protocol";
import { spyFastKdf } from "./helpers/fast_kdf";

/** Lightweight mock Worker transport running handleWorkerRequest asynchronously. */
class MockWorker implements WorkerLike {
  private readonly _listeners = new Set<
    (event: MessageEvent<WorkerResponse>) => void
  >();
  terminated = false;

  postMessage(message: WorkerRequest): void {
    void handleWorkerRequest(message).then((response) => {
      if (this.terminated) {
        return;
      }
      const event = { data: response } as MessageEvent<WorkerResponse>;
      for (const listener of this._listeners) {
        listener(event);
      }
    });
  }

  addEventListener(
    _type: "message",
    listener: (event: MessageEvent<WorkerResponse>) => void,
  ): void {
    this._listeners.add(listener);
  }

  removeEventListener(
    _type: "message",
    listener: (event: MessageEvent<WorkerResponse>) => void,
  ): void {
    this._listeners.delete(listener);
  }

  terminate(): void {
    this.terminated = true;
    this._listeners.clear();
  }
}

describe("Web Worker Handler & Client Contract", () => {
  beforeEach(() => {
    spyFastKdf();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("handles listFormats, capacity, encode, decode, and sanitized errors directly", async () => {
    const formatsRes = await handleWorkerRequest({ id: 1, type: "listFormats" });
    expect(formatsRes.ok).toBe(true);
    if (formatsRes.ok && formatsRes.type === "listFormats") {
      expect(formatsRes.result.formats.length).toBe(7);
    }

    const capRes = await handleWorkerRequest({ id: 2, type: "capacity" });
    expect(capRes.ok).toBe(true);
    if (capRes.ok && capRes.type === "capacity") {
      expect(capRes.result.tiers.length).toBe(4);
    }

    const secretPw = "worker-harbor-lantern-seal";
    const encRes = await handleWorkerRequest({
      id: 3,
      type: "encode",
      payload: {
        plaintext: "Top secret dispatch.",
        passphrase: secretPw,
        carrierId: "correspondence",
      },
    });
    expect(encRes.ok).toBe(true);
    if (!encRes.ok || encRes.type !== "encode") {
      throw new Error("Expected encode success");
    }
    expect(encRes.result.telemetry.protocol_version).toBe(0x21);
    expect(encRes.result.telemetry.protocol_hex).toBe("0x21");
    expect(encRes.result.telemetry.carrier_hex).toBe("0x01");
    expect(encRes.result.slot_map.highlight_spans.length).toBe(
      encRes.result.telemetry.total_slots,
    );

    const decRes = await handleWorkerRequest({
      id: 4,
      type: "decode",
      payload: {
        dispatchText: encRes.result.dispatch_text,
        passphrase: secretPw,
      },
    });
    expect(decRes.ok).toBe(true);
    if (decRes.ok && decRes.type === "decode") {
      expect(decRes.result.plaintext).toBe("Top secret dispatch.");
      expect(decRes.result.metadata.protocol_version).toBe(0x21);
      expect(decRes.result.metadata.protocol_hex).toBe("0x21");
      expect(decRes.result.metadata.carrier_hex).toBe("0x01");
    }

    // Wrong passphrase -> unified message, zero secret echo
    const badDec = await handleWorkerRequest({
      id: 5,
      type: "decode",
      payload: {
        dispatchText: encRes.result.dispatch_text,
        passphrase: "wrong-password-echo-check",
      },
    });
    expect(badDec.ok).toBe(false);
    if (!badDec.ok) {
      expect(badDec.error.code).toBe("VERIFICATION_FAILED");
      expect(badDec.error.message).toBe(VERIFICATION_FAILED_MESSAGE);
      expect(badDec.error.message).not.toContain("wrong-password-echo-check");
    }
  });

  it("correlates concurrent requests, reconstructs typed errors, and disposes cleanly", async () => {
    const worker = new MockWorker();
    const client = new SebaldWorkerClient(worker);

    const [formats, capacity, encoded] = await Promise.all([
      client.listFormats(),
      client.capacity(),
      client.encode({
        plaintext: "Concurrent worker check.",
        passphrase: "client-harbor-lantern-key",
        carrierId: 0x02,
      }),
    ]);

    expect(formats.formats.length).toBe(7);
    expect(capacity.tiers.map((t) => t.max_plaintext_bytes)).toEqual([
      32, 64, 128, 256,
    ]);
    expect(encoded.telemetry.carrier_id).toBe(0x02);

    const decoded = await client.decode({
      dispatchText: encoded.dispatch_text,
      passphrase: "client-harbor-lantern-key",
    });
    expect(decoded.plaintext).toBe("Concurrent worker check.");

    await expect(
      client.decode({
        dispatchText: encoded.dispatch_text,
        passphrase: "wrong",
      }),
    ).rejects.toBeInstanceOf(SebaldVerificationError);

    // Weak passphrase rejected without override
    await expect(
      client.encode({
        plaintext: "weak check",
        passphrase: "alpha beta gamma",
        carrierId: "neutral",
      }),
    ).rejects.toBeInstanceOf(WeakPassphraseError);

    // Over-budget takes precedence over weak passphrase
    await expect(
      client.encode({
        plaintext: "a".repeat(257),
        passphrase: "pw",
        carrierId: "neutral",
      }),
    ).rejects.toBeInstanceOf(BudgetError);

    // Weak passphrase succeeds with explicit override and decodes without restriction
    const weakEncoded = await client.encode({
      plaintext: "weak override ok",
      passphrase: "alpha beta gamma",
      carrierId: "neutral",
      allowWeakPassphrase: true,
    });
    const weakDecoded = await client.decode({
      dispatchText: weakEncoded.dispatch_text,
      passphrase: "alpha beta gamma",
    });
    expect(weakDecoded.plaintext).toBe("weak override ok");

    await expect(
      client.encode({
        plaintext: "ok",
        passphrase: "",
        carrierId: "neutral",
      }),
    ).rejects.toBeInstanceOf(ConfigError);

    client.dispose();
    expect(worker.terminated).toBe(true);
    await expect(client.listFormats()).rejects.toBeInstanceOf(SebaldError);
  });
});

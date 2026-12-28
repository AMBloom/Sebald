/** Typed client wrapper over the Sebald 2.0 Web Worker. */

import {
  BudgetError,
  ConfigError,
  SebaldError,
  SebaldVerificationError,
  WeakPassphraseError,
} from "../core/errors";
import type {
  CapacityResultPayload,
  DecodePayload,
  DecodeResultPayload,
  EncodePayload,
  EncodeResultPayload,
  FormatsResultPayload,
  SerializedError,
  WorkerRequest,
  WorkerResponse,
} from "./protocol";

/** Minimal Worker transport interface (injectable for deterministic tests). */
export interface WorkerLike {
  postMessage(message: WorkerRequest): void;
  addEventListener(
    type: "message",
    listener: (event: MessageEvent<WorkerResponse>) => void,
  ): void;
  removeEventListener(
    type: "message",
    listener: (event: MessageEvent<WorkerResponse>) => void,
  ): void;
  terminate(): void;
}

interface PendingEntry {
  readonly resolve: (response: WorkerResponse) => void;
  readonly reject: (reason: Error) => void;
}

function _reconstructError(err: SerializedError): Error {
  switch (err.code) {
    case "VERIFICATION_FAILED":
      return new SebaldVerificationError();
    case "BUDGET_EXCEEDED":
      return new BudgetError(err.message);
    case "CONFIGURATION_ERROR":
      return new ConfigError(err.message);
    case "WEAK_PASSPHRASE":
      return new WeakPassphraseError(err.message);
    case "INTERNAL_ERROR":
      return new SebaldError(err.message);
  }
}

/** Client managing request correlation and lifecycle for the Sebald Web Worker. */
export class SebaldWorkerClient {
  private readonly _worker: WorkerLike;
  private readonly _pending = new Map<number, PendingEntry>();
  private readonly _onMessage: (event: MessageEvent<WorkerResponse>) => void;
  private _nextId = 1;
  private _disposed = false;

  constructor(worker?: WorkerLike) {
    this._worker =
      worker ??
      new Worker(new URL("./sebald.worker.ts", import.meta.url), {
        type: "module",
      });

    this._onMessage = (event: MessageEvent<WorkerResponse>): void => {
      const response = event.data;
      const entry = this._pending.get(response.id);
      if (entry === undefined) {
        return;
      }
      this._pending.delete(response.id);
      entry.resolve(response);
    };

    this._worker.addEventListener("message", this._onMessage);
  }

  private _send(request: WorkerRequest): Promise<WorkerResponse> {
    if (this._disposed) {
      return Promise.reject(new SebaldError("Worker client has been disposed."));
    }
    return new Promise<WorkerResponse>((resolve, reject) => {
      this._pending.set(request.id, { resolve, reject });
      this._worker.postMessage(request);
    });
  }

  async encode(payload: EncodePayload): Promise<EncodeResultPayload> {
    const res = await this._send({
      id: this._nextId++,
      type: "encode",
      payload,
    });
    if (!res.ok) {
      throw _reconstructError(res.error);
    }
    if (res.type !== "encode") {
      throw new SebaldError("Unexpected worker response type.");
    }
    return res.result;
  }

  async decode(payload: DecodePayload): Promise<DecodeResultPayload> {
    const res = await this._send({
      id: this._nextId++,
      type: "decode",
      payload,
    });
    if (!res.ok) {
      throw _reconstructError(res.error);
    }
    if (res.type !== "decode") {
      throw new SebaldError("Unexpected worker response type.");
    }
    return res.result;
  }

  async listFormats(): Promise<FormatsResultPayload> {
    const res = await this._send({
      id: this._nextId++,
      type: "listFormats",
    });
    if (!res.ok) {
      throw _reconstructError(res.error);
    }
    if (res.type !== "listFormats") {
      throw new SebaldError("Unexpected worker response type.");
    }
    return res.result;
  }

  async capacity(): Promise<CapacityResultPayload> {
    const res = await this._send({
      id: this._nextId++,
      type: "capacity",
    });
    if (!res.ok) {
      throw _reconstructError(res.error);
    }
    if (res.type !== "capacity") {
      throw new SebaldError("Unexpected worker response type.");
    }
    return res.result;
  }

  dispose(): void {
    if (this._disposed) {
      return;
    }
    this._disposed = true;
    this._worker.removeEventListener("message", this._onMessage);
    const pendingEntries = Array.from(this._pending.values());
    this._pending.clear();
    for (const entry of pendingEntries) {
      entry.reject(new SebaldError("Worker client was disposed."));
    }
    this._worker.terminate();
  }
}

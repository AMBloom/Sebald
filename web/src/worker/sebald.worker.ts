/** Dedicated module Web Worker running Sebald 2.0 crypto off the main thread. */

import { handleWorkerRequest } from "./handler";
import type { WorkerRequest } from "./protocol";

const scope = self as unknown as DedicatedWorkerGlobalScope;

scope.onmessage = (event: MessageEvent<WorkerRequest>): void => {
  void handleWorkerRequest(event.data).then((response) => {
    scope.postMessage(response);
  });
};

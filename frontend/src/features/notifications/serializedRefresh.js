/**
 * Serialize durable-state refreshes and remember invalidations received while
 * a request is in flight, so a realtime event cannot be lost behind a stale
 * REST response.
 * @param {() => Promise<void>} refresh
 * @returns {{run: () => Promise<void>, stop: () => void}}
 */
export function createSerializedRefresh(refresh) {
  let pending = /** @type {Promise<void>|null} */ (null);
  let requestedAgain = false;
  let stopped = false;

  return {
    run() {
      if (stopped) return Promise.resolve();
      if (pending) {
        requestedAgain = true;
        return pending;
      }

      const current = (async () => {
        do {
          requestedAgain = false;
          await refresh();
        } while (requestedAgain && !stopped);
      })();
      pending = current;
      return current.finally(() => {
        if (pending === current) pending = null;
      });
    },
    stop() {
      stopped = true;
      requestedAgain = false;
    },
  };
}

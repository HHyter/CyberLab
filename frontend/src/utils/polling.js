/** @typedef {{setTimeout: (callback: () => void, delay: number) => number, clearTimeout: (timer: number) => void}} PollTimerHost */

/** Start non-overlapping recursive polling with explicit cancellation.
 * @param {number} intervalMs
 * @param {(signal: AbortSignal) => Promise<void>} poll
 * @param {PollTimerHost} [timers]
 * @returns {() => void} Stop polling, clear the timer, and abort an in-flight request.
 */
export function startRecursivePolling(intervalMs, poll, timers = window) {
  const controller = new AbortController();
  let active = true;
  /** @type {number | undefined} */
  let timer;

  const schedule = () => {
    if (!active || controller.signal.aborted) return;
    timer = timers.setTimeout(() => {
      timer = undefined;
      void poll(controller.signal).catch(() => {}).finally(() => schedule());
    }, intervalMs);
  };

  schedule();
  return () => {
    active = false;
    controller.abort();
    if (timer !== undefined) timers.clearTimeout(timer);
    timer = undefined;
  };
}

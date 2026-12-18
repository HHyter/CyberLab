import { startRecursivePolling } from './polling.js';

/** Return the cleanup used directly by the JobsPage effect when jobs are active.
 * @param {boolean} hasActiveJobs
 * @param {(signal: AbortSignal) => Promise<void>} load
 * @param {{setTimeout: (callback: () => void, delay: number) => number, clearTimeout: (id: number) => void}} [timers]
 * @returns {(() => void) | undefined}
 */
export function startJobsPolling(hasActiveJobs, load, timers) {
  if (!hasActiveJobs) return undefined;
  return startRecursivePolling(5000, load, timers);
}

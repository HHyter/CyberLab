/** Return a safe, user-facing message for an unknown caught value.
 * @param {unknown} error
 * @param {string} fallback
 */
export function errorMessage(error, fallback) {
  return error instanceof Error && error.message ? error.message : fallback;
}

/** @param {unknown} error */
export function isAbortError(error) {
  return error instanceof Error && error.name === 'AbortError';
}

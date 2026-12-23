// @ts-check

let csrfToken = '';
const DEFAULT_TIMEOUT_MS = 15000;

/** @typedef {{status?: number, code?: string}} ApiErrorFields */

/** Normalized API error that never includes transport internals. */
export class ApiError extends Error {
  /** @param {string} message @param {ApiErrorFields} [fields] */
  constructor(message, fields = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = fields.status;
    this.code = fields.code;
  }
}

/** @param {string} value */
export function setCsrfToken(value) {
  csrfToken = value || '';
}

/**
 * Call the same-origin API with session cookies, CSRF on writes, and a bounded
 * timeout. Mutations are never retried automatically.
 * @template T
 * @param {string} path
 * @param {RequestInit & {timeoutMs?: number, notifyOnUnauthorized?: boolean}} [options]
 * @returns {Promise<T | null>}
 */
export async function api(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const notifyOnUnauthorized = options.notifyOnUnauthorized !== false;
  const headers = new Headers(options.headers);
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrfToken && path !== '/api/v1/auth/login') {
    headers.set('X-CSRF-Token', csrfToken);
  }

  const controller = new AbortController();
  const requestedTimeout = options.timeoutMs;
  const timeoutMs = typeof requestedTimeout === 'number' && Number.isFinite(requestedTimeout)
    ? Math.max(1, requestedTimeout)
    : DEFAULT_TIMEOUT_MS;
  const callerSignal = options.signal;
  let timedOut = false;
  const abortFromCaller = () => controller.abort();
  if (callerSignal?.aborted) controller.abort();
  else callerSignal?.addEventListener('abort', abortFromCaller, { once: true });
  const timeout = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);
  const { timeoutMs: _timeoutMs, signal: _signal, notifyOnUnauthorized: _notifyOnUnauthorized, ...fetchOptions } = options;

  /** @type {Response} */
  let response;
  try {
    response = await fetch(path, {
      ...fetchOptions,
      method,
      headers,
      credentials: 'include',
      signal: controller.signal,
    });
  } catch {
    if (callerSignal?.aborted) throw new DOMException('Request cancelled.', 'AbortError');
    if (timedOut) throw new ApiError('The local API request timed out. Try again.', { code: 'timeout' });
    throw new ApiError('Cannot reach the local API. Check that the backend is running.', { code: 'network_error' });
  } finally {
    clearTimeout(timeout);
    callerSignal?.removeEventListener('abort', abortFromCaller);
  }

  if (response.status === 204) return null;
  /** @type {unknown} */
  let body;
  try {
    body = await response.json();
  } catch {
    if (response.ok) throw new ApiError('The API returned an invalid response.', { status: response.status, code: 'invalid_response' });
    body = {};
  }
  if (!response.ok) {
    const errorBody = body && typeof body === 'object'
      ? /** @type {{message?: unknown, detail?: unknown, code?: unknown}} */ (body)
      : {};
    const message = typeof errorBody.message === 'string'
      ? errorBody.message
      : typeof errorBody.detail === 'string' ? errorBody.detail : `Request failed (${response.status}).`;
    const error = new ApiError(message, {
      status: response.status,
      code: typeof errorBody.code === 'string' ? errorBody.code : undefined,
    });
    if (response.status === 401 && path !== '/api/v1/auth/login' && notifyOnUnauthorized && typeof window !== 'undefined') {
      window.dispatchEvent(new Event('cyberlab:unauthorized'));
    }
    throw error;
  }
  const result = /** @type {T} */ (body);
  return result;
}

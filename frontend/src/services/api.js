let csrfToken = '';

export function setCsrfToken(value) {
  csrfToken = value || '';
}

export async function api(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) };
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrfToken && path !== '/api/v1/auth/login') {
    headers['X-CSRF-Token'] = csrfToken;
  }

  let response;
  try {
    response = await fetch(path, {
      ...options,
      method,
      headers,
      credentials: 'include',
    });
  } catch {
    throw new Error('Cannot reach the local API. Check that the backend is running.');
  }

  if (response.status === 204) return null;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(body.message || body.detail || `Request failed (${response.status}).`);
    error.status = response.status;
    error.code = body.code;
    if (response.status === 401 && path !== '/api/v1/auth/login' && typeof window !== 'undefined') {
      window.dispatchEvent(new Event('cyberlab:unauthorized'));
    }
    throw error;
  }
  return body;
}

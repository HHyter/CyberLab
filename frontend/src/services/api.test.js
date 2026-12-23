import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import { api, setCsrfToken } from './api.js';

const originalFetch = globalThis.fetch;
const originalWindow = globalThis.window;

afterEach(() => {
  globalThis.fetch = originalFetch;
  if (originalWindow === undefined) delete globalThis.window;
  else globalThis.window = originalWindow;
  setCsrfToken('');
});

test('API client sends same-origin cookies and CSRF token on writes', async () => {
  setCsrfToken('test-csrf-token');
  let request;
  globalThis.fetch = async (path, options) => {
    request = { path, options };
    return new Response(JSON.stringify({ ok: true }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    });
  };

  const result = await api('/api/v1/users', {
    method: 'POST',
    body: JSON.stringify({ username: 'fixture-user' }),
  });

  assert.deepEqual(result, { ok: true });
  assert.equal(request.path, '/api/v1/users');
  assert.equal(request.options.credentials, 'include');
  assert.equal(request.options.headers.get('X-CSRF-Token'), 'test-csrf-token');
  assert.equal(request.options.headers.get('Content-Type'), 'application/json');
});

test('login does not attach a stale CSRF token and API errors keep status/code', async () => {
  setCsrfToken('stale-csrf-token');
  let request;
  globalThis.fetch = async (_path, options) => {
    request = options;
    return new Response(JSON.stringify({ code: 'invalid_credentials', message: 'Sign in failed.' }), {
      status: 401,
      headers: { 'Content-Type': 'application/json' },
    });
  };

  await assert.rejects(api('/api/v1/auth/login', { method: 'POST', body: '{}' }), (error) => {
    assert.equal(error.status, 401);
    assert.equal(error.code, 'invalid_credentials');
    return true;
  });
  assert.equal(request.credentials, 'include');
  assert.equal(request.headers.get('X-CSRF-Token'), null);
});

test('network failures return a local API error without leaking browser details', async () => {
  globalThis.fetch = async () => { throw new Error('private socket details'); };
  await assert.rejects(api('/api/v1/health'), (error) => {
    assert.equal(error.message, 'Cannot reach the local API. Check that the backend is running.');
    assert.equal(error.message.includes('private socket details'), false);
    return true;
  });
});

test('expired protected sessions notify the app shell to return to login', async () => {
  const events = [];
  globalThis.window = { dispatchEvent: (event) => events.push(event.type) };
  globalThis.fetch = async () => new Response(JSON.stringify({ code: 'unauthorized' }), { status: 401 });

  await assert.rejects(api('/api/v1/users'));
  assert.deepEqual(events, ['cyberlab:unauthorized']);
});

test('session probes can handle stale 401 responses without expiring a newer login', async () => {
  const events = [];
  globalThis.window = { dispatchEvent: (event) => events.push(event.type) };
  globalThis.fetch = async () => new Response(JSON.stringify({ code: 'unauthorized' }), { status: 401 });

  await assert.rejects(api('/api/v1/auth/me', { notifyOnUnauthorized: false }));
  assert.deepEqual(events, []);
});

test('API client normalizes authorization, not-found, validation and server errors', async () => {
  for (const status of [403, 404, 422, 500]) {
    globalThis.fetch = async () => new Response(JSON.stringify({ code: `code-${status}`, message: `safe-${status}` }), { status });
    await assert.rejects(api('/api/v1/inventory/vms'), (error) => {
      assert.equal(error.status, status);
      assert.equal(error.code, `code-${status}`);
      assert.equal(error.message, `safe-${status}`);
      return true;
    });
  }
});

test('API timeout aborts the request and never exposes transport output', async () => {
  globalThis.fetch = async (_path, options) => new Promise((_resolve, reject) => {
    options.signal.addEventListener('abort', () => reject(new Error('private transport detail')), { once: true });
  });
  await assert.rejects(api('/api/v1/jobs', { timeoutMs: 2 }), (error) => {
    assert.equal(error.code, 'timeout');
    assert.equal(error.message.includes('private transport detail'), false);
    return true;
  });
});

test('caller cancellation propagates AbortError and does not retry', async () => {
  const controller = new AbortController();
  let calls = 0;
  globalThis.fetch = async (_path, options) => {
    calls += 1;
    return new Promise((_resolve, reject) => {
      options.signal.addEventListener('abort', () => reject(new Error('aborted')), { once: true });
    });
  };
  const pending = api('/api/v1/jobs/queued-action', {
    method: 'POST',
    body: '{}',
    signal: controller.signal,
  });
  controller.abort();
  await assert.rejects(pending, (error) => error.name === 'AbortError');
  assert.equal(calls, 1);
});

test('malformed successful JSON is rejected as a safe normalized error', async () => {
  globalThis.fetch = async () => new Response('not-json', { status: 200 });
  await assert.rejects(api('/api/v1/inventory/vms'), (error) => {
    assert.equal(error.code, 'invalid_response');
    assert.equal(error.status, 200);
    return true;
  });
});

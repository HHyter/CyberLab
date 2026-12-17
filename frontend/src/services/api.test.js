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
  assert.equal(request.options.headers['X-CSRF-Token'], 'test-csrf-token');
  assert.equal(request.options.headers['Content-Type'], 'application/json');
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
  assert.equal(request.headers['X-CSRF-Token'], undefined);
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

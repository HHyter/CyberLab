import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import configFactory from './vite.config.js';

const originalTarget = process.env.VITE_API_PROXY_TARGET;

afterEach(() => {
  if (originalTarget === undefined) delete process.env.VITE_API_PROXY_TARGET;
  else process.env.VITE_API_PROXY_TARGET = originalTarget;
});

test('Vite API proxy accepts loopback and rejects remote targets', () => {
  process.env.VITE_API_PROXY_TARGET = 'http://127.0.0.1:8011';
  const config = configFactory({ mode: 'test' });
  assert.equal(config.server.proxy['/api/v1'].target, 'http://127.0.0.1:8011');
  assert.equal(config.server.proxy['/ws'].ws, true);
  assert.equal(config.server.proxy['/ws'].target, 'http://127.0.0.1:8011');

  process.env.VITE_API_PROXY_TARGET = 'http://[::1]:8011';
  const ipv6Config = configFactory({ mode: 'test' });
  assert.equal(ipv6Config.server.proxy['/api/v1'].target, 'http://[::1]:8011');

  process.env.VITE_API_PROXY_TARGET = 'http://192.0.2.10:8011';
  assert.throws(() => configFactory({ mode: 'test' }), /loopback host/);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { isKnownAppPath, resolveAppPath, resolvePostLoginPath } from './routePaths.js';

const allowedPaths = new Set(['/dashboard', '/users', '/assets']);

test('keeps a known protected route and the login route', () => {
  assert.equal(resolveAppPath('/assets', allowedPaths), '/assets');
  assert.equal(resolveAppPath('/login', allowedPaths), '/login');
});

test('normalizes unknown and empty paths to the dashboard', () => {
  assert.equal(resolveAppPath('/future-module', allowedPaths), '/dashboard');
  assert.equal(resolveAppPath('', allowedPaths), '/dashboard');
});

test('login completion redirects from the login route and preserves protected destinations', () => {
  assert.equal(resolvePostLoginPath('/login', allowedPaths), '/dashboard');
  assert.equal(resolvePostLoginPath('/users', allowedPaths), '/users');
  assert.equal(resolvePostLoginPath('/future-module', allowedPaths), '/dashboard');
});

test('supports numeric protected VM and asset detail routes without accepting arbitrary paths', () => {
  assert.equal(resolveAppPath('/assets/12', allowedPaths), '/assets/12');
  assert.equal(resolveAppPath('/vms/3', allowedPaths), '/vms/3');
  assert.equal(resolveAppPath('/assets/not-a-number', allowedPaths), '/dashboard');
  assert.equal(isKnownAppPath('/assets/0', allowedPaths), false);
  assert.equal(resolveAppPath('/assets/12?tab=vm', allowedPaths), '/assets/12');
});

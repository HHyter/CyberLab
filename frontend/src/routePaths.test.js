import test from 'node:test';
import assert from 'node:assert/strict';
import { resolveAppPath } from './routePaths.js';

const allowedPaths = new Set(['/dashboard', '/users', '/assets']);

test('keeps a known protected route and the login route', () => {
  assert.equal(resolveAppPath('/assets', allowedPaths), '/assets');
  assert.equal(resolveAppPath('/login', allowedPaths), '/login');
});

test('normalizes unknown and empty paths to the dashboard', () => {
  assert.equal(resolveAppPath('/future-module', allowedPaths), '/dashboard');
  assert.equal(resolveAppPath('', allowedPaths), '/dashboard');
});

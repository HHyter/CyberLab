import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

test('admin password reset uses the protected API, confirmation, and single-flight guard', async () => {
  const source = await readFile(new URL('./UsersPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /\/api\/v1\/users\/\$\{user\.id\}\/reset-password/);
  assert.match(source, /new_password: resetPassword/);
  assert.match(source, /All existing sessions will be revoked/);
  assert.match(source, /runSingleFlight\(inFlightRef\.current, `user-password-reset:/);
  assert.match(source, /minLength=\{12\} maxLength=\{256\}/);
  assert.match(source, /setResetPassword\(''\)/);
});

test('resource history is read from the persisted API and labels an empty history explicitly', async () => {
  const source = await readFile(new URL('../resources/ResourcesPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /\/api\/v1\/monitoring\/history\?hours=24/);
  assert.match(source, /Persisted host resource history/);
  assert.match(source, /No persisted measurements are available yet/);
  assert.match(source, /historyError/);
  assert.match(source, /AbortController/);
  assert.match(source, /controller\.abort\(\)/);
  assert.doesNotMatch(source, /mock|fixture|demo data/i);
});

test('VM unregistration is a confirmed CyberLab archive and never calls a provider action', async () => {
  const source = await readFile(new URL('../inventory/VMsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /\/api\/v1\/inventory\/vms\/\$\{vm\.id\}.*method: 'DELETE'/);
  assert.match(source, /Unregister VM from CyberLab/);
  assert.match(source, /does not power off, delete, or modify the provider VM/);
  assert.match(source, /runSingleFlight\(inFlightRef\.current, `vm-unregister:/);
  assert.doesNotMatch(source, /\/api\/v1\/jobs\/vms\/.*restart/);
});

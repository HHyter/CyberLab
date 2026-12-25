import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const assetsPageUrl = new URL('./AssetsPage.jsx', import.meta.url);
const taxonomyUrl = new URL('./AssetTaxonomyManager.jsx', import.meta.url);
const lifecycleUrl = new URL('./LifecycleControls.jsx', import.meta.url);

test('asset groups and tags use persisted APIs and expose Admin-gated assignment', async () => {
  const [assets, taxonomy] = await Promise.all([
    readFile(assetsPageUrl, 'utf8'),
    readFile(taxonomyUrl, 'utf8'),
  ]);
  for (const endpoint of ['/api/v1/inventory/asset-groups', '/api/v1/inventory/asset-tags']) {
    assert.ok(assets.includes(endpoint), `expected asset page integration for ${endpoint}`);
    assert.ok(taxonomy.includes(endpoint), `expected taxonomy management for ${endpoint}`);
  }
  assert.match(assets, /permissions\.includes\('inventory:manage'\)/);
  assert.match(assets, /group_id: form\.group_id/);
  assert.match(assets, /tag_ids: form\.tag_ids/);
  assert.match(taxonomy, /runSingleFlight\(locksRef\.current, `delete:/);
  assert.match(taxonomy, /ConfirmDialog/);
  assert.match(taxonomy, /assigned groups and tags must be removed from assets before deletion/i);
});

test('VM lifecycle controls confirm durable jobs and retain an idempotency key after an ambiguous response', async () => {
  const source = await readFile(lifecycleUrl, 'utf8');
  assert.match(source, /\/api\/v1\/jobs\/vms\/\$\{vm\.id\}/);
  assert.match(source, /Idempotency-Key/);
  assert.match(source, /pending\.idempotencyKey/);
  assert.match(source, /pendingTriggerRef/);
  assert.match(source, /returnFocusTarget=\{pendingTriggerRef\.current\}/);
  assert.match(source, /graceful shutdown first/i);
  assert.match(source, /provider confirms it is stopped/i);
  assert.match(source, /uncertain and will not be retried automatically/i);
  assert.match(source, /ConfirmDialog/);
});

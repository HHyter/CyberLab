import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const pageUrl = new URL('./NetworksPage.jsx', import.meta.url);

test('network inventory page uses persisted APIs for networks, interfaces, IPs and VM references', async () => {
  const source = await readFile(pageUrl, 'utf8');
  for (const endpoint of ['/api/v1/networks', '/api/v1/interfaces', '/api/v1/ip-addresses', '/api/v1/inventory/vms']) {
    assert.ok(source.includes(endpoint), `expected the API integration for ${endpoint}`);
  }
  assert.match(source, /networks:manage/);
  assert.match(source, /method: editingNetworkId \? 'PATCH' : 'POST'/);
  assert.match(source, /method: editingInterfaceId \? 'PATCH' : 'POST'/);
  assert.match(source, /method: editingIpId \? 'PATCH' : 'POST'/);
});

test('network and VM interface deletion require confirmation and prevent overlapping writes', async () => {
  const source = await readFile(pageUrl, 'utf8');
  assert.match(source, /confirmThenRun\(`Delete the CyberLab record/);
  assert.match(source, /confirmThenRun\(`Delete interface/);
  assert.match(source, /confirmThenRun\(`Delete \$\{item\.address\}/);
  assert.match(source, /runSingleFlight\(inFlightRef\.current, `network-delete:/);
  assert.match(source, /runSingleFlight\(inFlightRef\.current, `interface-delete:/);
  assert.match(source, /runSingleFlight\(inFlightRef\.current, `ip-delete:/);
});

test('network inventory keeps declared topology separate from live verification and host changes', async () => {
  const source = await readFile(pageUrl, 'utf8');
  assert.match(source, /static documentation, not live network measurements/);
  assert.match(source, /does not configure adapters, routes, firewall rules or isolation/);
  assert.match(source, /No host, firewall, route, adapter or VM power state has been changed/);
  assert.match(source, /AbortController/);
  assert.match(source, /controller\.abort\(\)/);
  assert.doesNotMatch(source, /mock data|fake live/i);
});

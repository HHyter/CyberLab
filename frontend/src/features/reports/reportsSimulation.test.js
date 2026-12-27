import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { formatSimulationTimestamp } from '../security/simulationFormatters.js';

const source = (relative) => new URL(relative, import.meta.url);

test('simulation page uses the real metadata API and never invokes a VM or command', async () => {
  const page = await readFile(source('../security/SimulationsPage.jsx'), 'utf8');
  const app = await readFile(source('../../App.jsx'), 'utf8');
  for (const route of ['/api/v1/scenarios', '/api/v1/inventory/vms?page=1&page_size=100', '/api/v1/simulations']) assert.ok(page.includes(route));
  assert.match(page, /\/api\/v1\/simulations\/\$\{simulation\.id\}\/alert-suggestions/);
  assert.match(page, /\/api\/v1\/simulations\/\$\{simulation\.id\}\/alerts\/confirm/);
  assert.match(page, /Find matching alerts/);
  assert.match(page, /Confirm and link/);
  assert.match(page, /Finish with confirmed alert/);
  assert.match(page, /Time from session start to alert/);
  assert.match(page, /Time from alert to notification record/);
  assert.match(page, /evidence_source: 'correlated_alert', detected: true/);
  assert.doesNotMatch(page, /\/api\/v1\/vms(?:\?|['"`])/);
  assert.match(page, /method: 'POST'/);
  assert.match(page, /window\.confirm/);
  assert.match(page, /evidence_source: 'unknown'/);
  assert.match(page, /detection_latency_ms == null \? unknownValue/);
  assert.match(page, /Started \/ ended \(UTC\)/);
  assert.match(page, /sessions\.length === 1 \? 'session' : 'sessions'/);
  assert.match(page, /Match method: \{alert\.match_method\}/);
  assert.match(page, /Recorded source VM/);
  assert.match(page, /Recorded target VM/);
  assert.doesNotMatch(page, /\u2192/);
  assert.match(page, /AbortController/);
  assert.doesNotMatch(page, /child_process|subprocess|vmrun|VBoxManage|run-exploit|shell=True/);
  assert.match(app, /id: 'simulations',[^\n]*permission: 'security:summary:read'/);
  assert.match(app, /<SimulationsPage canManage=\{permissions\.includes\('simulations:manage'\)\} \/>/);
});

test('simulation timestamps render in UTC and preserve unknown or invalid values', () => {
  const actual = formatSimulationTimestamp('2026-12-19T05:30:00Z');
  assert.match(actual, /19 Dec 2026/);
  assert.match(actual, /05:30:00 UTC$/);
  assert.equal(formatSimulationTimestamp('2026-12-19T08:30:00+03:00'), actual);
  assert.equal(formatSimulationTimestamp(null), 'Unknown');
  assert.equal(formatSimulationTimestamp('not-a-timestamp'), 'Unknown');
});

test('report page exposes only role-authorized export kinds and prevents duplicate downloads', async () => {
  const page = await readFile(source('./ReportsPage.jsx'), 'utf8');
  assert.match(page, /reports:export/);
  assert.match(page, /security:raw:read/);
  assert.match(page, /security:summary:read/);
  assert.match(page, /inFlightRef\.current/);
  assert.match(page, /AbortController/);
  assert.match(page, /15_000/);
  assert.match(page, /clearTimeout/);
  assert.match(page, /\/api\/v1\/reports\/\$\{report\.kind\}\.csv/);
  assert.match(page, /credentials: 'include'/);
  assert.match(page, /filters\[report\.kind\]/);
  assert.match(page, /params\.set\(report\.kind === 'assets' \? 'asset_type'/);
  assert.match(page, /cyberlab-\$\{report\.kind\}\.csv/);
  assert.match(page, /cyberlab:unauthorized/);
  assert.match(page, /response\.status === 401/);
  assert.doesNotMatch(page, /localStorage|password|DATABASE_URL/);
});

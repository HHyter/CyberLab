import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { buildManualSimulationResult, buildSimulationTimeline, formatSimulationTimestamp } from '../security/simulationFormatters.js';

const source = (relative) => new URL(relative, import.meta.url);

test('simulation page uses the real metadata API and never invokes a VM or command', async () => {
  const page = await readFile(source('../security/SimulationsPage.jsx'), 'utf8');
  const app = await readFile(source('../../App.jsx'), 'utf8');
  for (const route of ['/api/v1/scenarios', '/api/v1/inventory/vms?page=1&page_size=100', '/api/v1/simulations']) assert.ok(page.includes(route));
  assert.match(page, /\/api\/v1\/simulations\/\$\{simulation\.id\}\/alert-suggestions/);
  assert.match(page, /\/api\/v1\/simulations\/\$\{simulation\.id\}\/alerts\/confirm/);
  assert.match(page, /Find matching alerts/);
  assert.match(page, /Checking matching alerts/);
  assert.match(page, /simulation\.status === 'running'/);
  assert.match(page, /startRecursivePolling\(30_000, refreshSuggestions\)/);
  assert.match(page, /stopPolling\(\)/);
  assert.match(page, /buildSimulationTimeline\(simulation\)/);
  assert.match(page, /Evidence timeline/);
  assert.match(page, /Confirm and link/);
  assert.match(page, /Finish with confirmed alert/);
  assert.match(page, /Finish with manual observation/);
  assert.match(page, /hasTimestampedManualEvidence\(simulation\)/);
  assert.match(page, /Observed detection outcome/);
  assert.match(page, /Observation notes/);
  assert.match(page, /buildManualSimulationResult/);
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
  assert.match(page, /Recorded source VM/);
  assert.match(page, /Recorded target VM/);
  const formatters = await readFile(source('../security/simulationFormatters.js'), 'utf8');
  assert.match(formatters, /alert\.match_method/);
  assert.doesNotMatch(page, /\u2192/);
  assert.match(page, /AbortController/);
  assert.doesNotMatch(page, /child_process|subprocess|vmrun|VBoxManage|run-exploit|shell=True/);
  assert.match(app, /id: 'simulations',[^\n]*permission: 'security:summary:read'/);
  assert.match(app, /<SimulationsPage canManage=\{permissions\.includes\('simulations:manage'\)\} \/>/);
});

test('manual simulation outcomes require an explicit result and notes and never claim latency', () => {
  assert.deepEqual(buildManualSimulationResult(true, '  Observed alert in target console.  '), {
    result: {
      evidence_source: 'manual',
      detected: true,
      notes: 'Observed alert in target console.',
    },
  });
  assert.deepEqual(buildManualSimulationResult(false, 'No alert appeared during the observation window.'), {
    result: {
      evidence_source: 'manual',
      detected: false,
      notes: 'No alert appeared during the observation window.',
    },
  });
  assert.equal(buildManualSimulationResult(null, 'Observed output.'), null);
  assert.equal(buildManualSimulationResult(true, '   '), null);
  assert.doesNotMatch(JSON.stringify(buildManualSimulationResult(true, 'Observed output.')), /latency/);
});

test('simulation timeline orders persisted event times and marks manual links without inventing source time', () => {
  const timeline = buildSimulationTimeline({
    id: 3,
    scenario_title: 'Benign review',
    status: 'completed',
    created_at: '2026-12-27T10:00:00Z',
    started_at: '2026-12-27T10:01:00Z',
    ended_at: '2026-12-27T10:05:00Z',
    alerts: [
      {
        alert_id: 20,
        rule_id: 'fixture-rule',
        severity: 'medium',
        event_at: '2026-12-27T10:02:00Z',
        notification_at: '2026-12-27T10:02:01Z',
        match_method: 'confirmed_source',
        match_reason: 'Time and target Agent asset matched.',
        linked_at: '2026-12-27T10:03:00Z',
      },
      {
        alert_id: 21,
        rule_id: 'manual-rule',
        severity: 'low',
        event_at: null,
        notification_at: null,
        match_method: 'manual',
        match_reason: 'Owner reviewed the alert manually.',
        linked_at: '2026-12-27T10:04:00Z',
      },
    ],
  });
  assert.deepEqual(timeline.map((item) => item.label), [
    'Session planned',
    'Recording started',
    'Alert #20 occurred',
    'Notification recorded for alert #20',
    'Alert link confirmed for #20',
    'Alert #21 linked manually',
    'Recording ended',
  ]);
  assert.match(timeline[5].detail, /Source event time unavailable/);
  assert.match(formatSimulationTimestamp(timeline[3].timestamp), /10:02:01 UTC$/);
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

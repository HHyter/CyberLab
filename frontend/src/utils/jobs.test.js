import assert from 'node:assert/strict';
import test from 'node:test';
import { canCloseUnconfirmedJob } from './jobs.js';

const now = Date.parse('2026-12-27T12:00:00.000Z');
const baseJob = {
  id: 'job-1',
  vm_id: 1,
  vm_name: 'Kali UAT',
  vm_provider: 'virtualbox',
  vm_identifier: 'provider-1',
  vm_provider_available: true,
  vm_observed_status: 'suspended',
  vm_stale: false,
  vm_observed_at: '2026-12-27T11:59:30.000Z',
  action: 'start',
  status: 'uncertain',
  attempt_count: 1,
  request_id: 'request-1',
  state_before: 'stopped',
  state_after: null,
  result: { phase: 'provider_command_timeout' },
  error_code: 'provider_timeout',
  human_result: 'Completion remains unknown.',
  duration_ms: 10_000,
  created_at: '2026-12-27T11:58:00.000Z',
  started_at: '2026-12-27T11:58:00.000Z',
  finished_at: '2026-12-27T11:58:10.000Z',
};

test('uncertain job can be closed only with a fresh observation newer than the job', () => {
  assert.equal(canCloseUnconfirmedJob(baseJob, now), true);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_stale: true }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_provider_available: false }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, status: 'succeeded' }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_observed_status: 'unknown' }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_observed_at: '2026-12-27T11:58:10.000Z' }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_observed_at: '2026-12-27T11:57:00.000Z' }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_observed_at: '2026-12-27T12:00:01.000Z' }, now), false);
  assert.equal(canCloseUnconfirmedJob({ ...baseJob, vm_observed_at: 'invalid' }, now), false);
});

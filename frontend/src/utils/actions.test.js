import assert from 'node:assert/strict';
import { test } from 'node:test';
import { availableVmActions, confirmThenRun, hasFreshObservation, runSingleFlight, vmActionUnavailableMessage, vmObservedStateExplanation } from './actions.js';
import { startRecursivePolling } from './polling.js';
import { startJobsPolling } from './jobsPolling.js';

function deferred() {
  /** @type {(value: void) => void} */
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve: () => resolve() };
}

function fakeTimers() {
  let nextId = 0;
  const callbacks = new Map();
  const cleared = [];
  return {
    callbacks,
    cleared,
    setTimeout(callback, delay) {
      const id = ++nextId;
      callbacks.set(id, { callback, delay });
      return id;
    },
    clearTimeout(id) {
      cleared.push(id);
      callbacks.delete(id);
    },
    run(id) {
      const timer = callbacks.get(id);
      assert.ok(timer, `timer ${id} exists`);
      callbacks.delete(id);
      timer.callback();
    },
  };
}

test('a declined confirmation prevents the action from running', async () => {
  let calls = 0;
  const confirmed = await confirmThenRun(
    'Archive record?',
    async () => { calls += 1; },
    (message) => { assert.equal(message, 'Archive record?'); return false; },
  );
  assert.equal(confirmed, false);
  assert.equal(calls, 0);
});

test('VMware unknown state explains why lifecycle actions stay disabled', () => {
  const vm = {
    provider: 'vmware',
    observed_status: 'unknown',
    raw_state: 'not-in-running-list',
    observed_at: new Date().toISOString(),
    stale: false,
    asset: null,
  };
  assert.match(vmObservedStateExplanation(vm), /không phân biệt được hai trạng thái/);
  assert.match(vmActionUnavailableMessage(vm, true), /danh sách VMware đang chạy không gồm VM đã dừng hoặc tạm ngưng/i);
});

test('asset association does not gate action availability explanations', () => {
  const vm = {
    observed_status: 'stopped',
    raw_state: 'powered-off-no-lock-or-suspend-state',
    observed_at: new Date().toISOString(),
    stale: false,
    asset: null,
  };
  assert.match(vmObservedStateExplanation(vm), /không có dấu khóa VMware/);
  assert.match(vmActionUnavailableMessage(vm, false), /Vai trò của bạn không được phép/);
  assert.match(vmActionUnavailableMessage(vm, true), /Hypervisor chưa xác nhận thao tác nào an toàn/);
});

test('fresh authorized unlinked VMware observation exposes Start; unknown or stale state does not', () => {
  const unlinkedStoppedVm = {
    provider: 'vmware',
    observed_status: 'stopped',
    capabilities: ['start', 'graceful_shutdown', 'suspend', 'resume'],
    observed_at: new Date().toISOString(),
    stale: false,
    asset: null,
  };
  assert.deepEqual(availableVmActions(unlinkedStoppedVm, true).map((item) => item.action), ['start']);
  assert.deepEqual(availableVmActions({ ...unlinkedStoppedVm, observed_status: 'unknown' }, true), []);
  assert.deepEqual(availableVmActions({ ...unlinkedStoppedVm, stale: true }, true), []);
  assert.deepEqual(availableVmActions(unlinkedStoppedVm, false), []);
  assert.deepEqual(availableVmActions({ ...unlinkedStoppedVm, observed_at: null }, true), []);
});

test('restart is available only for fresh running observations with explicit capability', () => {
  const runningVm = {
    provider: 'vmware',
    observed_status: 'running',
    capabilities: ['restart', 'graceful_shutdown'],
    observed_at: new Date().toISOString(),
    stale: false,
    asset: null,
  };
  assert.deepEqual(availableVmActions(runningVm, true).map((item) => item.action), ['restart', 'graceful_shutdown']);
  assert.deepEqual(availableVmActions({ ...runningVm, capabilities: ['graceful_shutdown'] }, true).map((item) => item.action), ['graceful_shutdown']);
  assert.deepEqual(availableVmActions({ ...runningVm, observed_status: 'stopped' }, true), []);
  assert.deepEqual(availableVmActions({ ...runningVm, stale: true }, true), []);
  assert.deepEqual(availableVmActions(runningVm, false), []);
});

test('unavailable provider blocks lifecycle actions and explains the provider failure', () => {
  const vm = {
    provider: 'vmware',
    observed_status: 'stopped',
    capabilities: ['start'],
    observed_at: '2026-12-18T00:00:00Z',
    stale: false,
    asset: null,
  };
  assert.deepEqual(availableVmActions(vm, true, false), []);
  assert.match(vmActionUnavailableMessage(vm, true, false, 'provider_missing'), /Không tìm thấy CLI hypervisor đã cấu hình/);
});

test('VMware lock and stale observations explain why actions are withheld', () => {
  const locked = { observed_status: 'unknown', raw_state: 'vmware-lock-marker-present', stale: false, observed_at: new Date().toISOString() };
  assert.match(vmActionUnavailableMessage(locked, true), /Dấu khóa VMware có thể thuộc VM đang chạy hoặc là khóa cũ/);
  assert.match(vmActionUnavailableMessage({ ...locked, stale: true }, true), /đã cũ hoặc quá hai phút/);
});

test('action availability expires at the backend two-minute freshness boundary', () => {
  const now = Date.now();
  assert.equal(hasFreshObservation({ stale: false, observed_at: new Date(now - 119_000).toISOString() }, now), true);
  assert.equal(hasFreshObservation({ stale: false, observed_at: new Date(now - 121_000).toISOString() }, now), false);
  assert.equal(hasFreshObservation({ stale: false, observed_at: 'not-a-date' }, now), false);
});

test('the default confirmation uses the browser dialog and cancellation is side-effect free', async () => {
  const previousWindow = Object.getOwnPropertyDescriptor(globalThis, 'window');
  let message = '';
  let calls = 0;
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: { confirm: (value) => { message = value; return false; } },
  });
  try {
    assert.equal(await confirmThenRun('Archive this asset?', async () => { calls += 1; }), false);
    assert.equal(message, 'Archive this asset?');
    assert.equal(calls, 0);
  } finally {
    if (previousWindow) Object.defineProperty(globalThis, 'window', previousWindow);
    else delete globalThis.window;
  }
});

test('a confirmed action runs once and propagates operation errors', async () => {
  let calls = 0;
  assert.equal(await confirmThenRun('Disable account?', async () => { calls += 1; }, () => true), true);
  assert.equal(calls, 1);
  await assert.rejects(confirmThenRun('Delete?', async () => { throw new Error('failed'); }, () => true), /failed/);
});

test('single-flight prevents duplicate writes and releases its key after completion', async () => {
  const locks = new Set();
  const pending = deferred();
  let calls = 0;
  const first = runSingleFlight(locks, 'asset-save', async () => { calls += 1; await pending.promise; });
  assert.equal(await runSingleFlight(locks, 'asset-save', async () => { calls += 1; }), false);
  assert.equal(calls, 1);
  pending.resolve();
  assert.equal(await first, true);
  assert.equal(await runSingleFlight(locks, 'asset-save', async () => { calls += 1; }), true);
  assert.equal(calls, 2);
});

test('single-flight releases its key when a write fails', async () => {
  const locks = new Set();
  await assert.rejects(runSingleFlight(locks, 'user-save', async () => { throw new Error('write failed'); }), /write failed/);
  assert.equal(locks.has('user-save'), false);
  assert.equal(await runSingleFlight(locks, 'user-save', async () => {}), true);
});

test('recursive polling serializes requests and clears its pending timer on stop', async () => {
  const timers = fakeTimers();
  const pending = deferred();
  const signals = [];
  let calls = 0;
  const stop = startRecursivePolling(5000, async (signal) => {
    calls += 1;
    signals.push(signal);
    await pending.promise;
  }, timers);
  assert.equal(timers.callbacks.size, 1);
  const firstId = [...timers.callbacks.keys()][0];
  timers.run(firstId);
  assert.equal(calls, 1);
  assert.equal(timers.callbacks.size, 0);
  pending.resolve();
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(timers.callbacks.size, 1);
  const nextId = [...timers.callbacks.keys()][0];
  stop();
  assert.equal(signals[0].aborted, true);
  assert.deepEqual(timers.cleared, [nextId]);
  assert.equal(timers.callbacks.size, 0);
  assert.equal(calls, 1);
});

test('stopping polling during a request prevents another timer from being scheduled', async () => {
  const timers = fakeTimers();
  const pending = deferred();
  const stop = startRecursivePolling(1000, async () => pending.promise, timers);
  timers.run([...timers.callbacks.keys()][0]);
  stop();
  pending.resolve();
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(timers.callbacks.size, 0);
});

test('the JobsPage effect gets cleanup on unmount and stops when jobs become terminal', () => {
  const timers = fakeTimers();
  let calls = 0;
  const load = async () => { calls += 1; };
  assert.equal(startJobsPolling(false, load, timers), undefined);
  assert.equal(timers.callbacks.size, 0);

  const cleanupFromEffect = startJobsPolling(true, load, timers);
  assert.equal(typeof cleanupFromEffect, 'function');
  assert.equal(timers.callbacks.size, 1);
  cleanupFromEffect?.();
  assert.equal(timers.callbacks.size, 0);
  assert.deepEqual(timers.cleared, [1]);
  assert.equal(calls, 0);
});

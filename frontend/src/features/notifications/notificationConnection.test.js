import assert from 'node:assert/strict';
import test from 'node:test';
import { createNotificationConnection, parseNotificationEvent } from './notificationConnection.js';
import { createSerializedRefresh } from './serializedRefresh.js';

class FakeSocket {
  readyState = 0;
  onopen = null;
  onmessage = null;
  onerror = null;
  onclose = null;
  closeCalls = [];
  open() { this.readyState = 1; this.onopen?.(); }
  message(data) { this.onmessage?.({ data: JSON.stringify(data) }); }
  close(code = 1000, reason = '') { this.closeCalls.push({ code, reason }); this.readyState = 3; this.onclose?.(); }
}

function event(id, notificationId = 1) {
  return {
    type: 'notification.created', id, occurred_at: '2026-12-19T12:00:00Z',
    data: { notification_id: notificationId, incident_id: 2, alert_id: 3, severity: 'high', message: 'A security incident is ready for review.' },
  };
}

test('parser rejects malformed payloads and heartbeat frames', () => {
  assert.equal(parseNotificationEvent('{bad'), null);
  assert.equal(parseNotificationEvent(JSON.stringify({ type: 'heartbeat' })), null);
  assert.equal(parseNotificationEvent(JSON.stringify({ ...event('ok'), data: { ...event('ok').data, severity: 'credential' } })), null);
  assert.equal(parseNotificationEvent(JSON.stringify(event('ok')))?.id, 'ok');
});

test('connection deduplicates event IDs, reconciles after reconnect, and cancels timers on cleanup', () => {
  const sockets = [];
  const timers = new Map();
  const states = [];
  const received = [];
  let reconciliations = 0;
  let nextTimer = 1;
  const stop = createNotificationConnection({
    url: 'ws://127.0.0.1/ws/events',
    socketFactory: (url) => { assert.equal(url, 'ws://127.0.0.1/ws/events'); const socket = new FakeSocket(); sockets.push(socket); return socket; },
    onEvent: (value) => received.push(value),
    onState: (value) => states.push(value),
    onReconnect: () => { reconciliations += 1; },
    random: () => 0.5,
    schedule: (callback, delay) => { const id = nextTimer++; timers.set(id, { callback, delay }); return id; },
    cancel: (id) => timers.delete(id),
  });

  assert.equal(sockets.length, 1);
  sockets[0].open();
  sockets[0].message(event('stable-id'));
  sockets[0].message(event('stable-id'));
  sockets[0].message({ type: 'notification.created', id: 'bad', data: {} });
  assert.equal(received.length, 1);
  sockets[0].close(1006, 'network');
  assert.equal(timers.size, 1);
  assert.ok(timers.values().next().value.delay <= 700);
  const retry = timers.values().next().value.callback;
  timers.clear();
  retry();
  sockets[1].open();
  sockets[1].message(event('stable-id'));
  sockets[1].message(event('new-id', 2));
  assert.equal(received.length, 2);
  assert.equal(reconciliations, 2);
  stop();
  assert.equal(timers.size, 0);
  assert.equal(sockets[1].closeCalls[0].code, 1000);
  assert.equal(states.at(-1), 'offline');
});

test('connection backoff stays bounded and cleanup prevents future reconnect', () => {
  let timerCallback;
  const timers = new Map();
  const sockets = [];
  const stop = createNotificationConnection({
    url: 'ws://localhost/ws/events',
    socketFactory: () => { const socket = new FakeSocket(); sockets.push(socket); return socket; },
    onEvent: () => {}, onState: () => {}, onReconnect: () => {}, random: () => 1,
    schedule: (callback, delay) => { timerCallback = callback; timers.set(1, delay); return 1; },
    cancel: () => timers.clear(),
  });
  for (let count = 0; count < 9; count += 1) sockets.at(-1).close(1006, 'network');
  assert.ok(timers.get(1) <= 36000);
  stop();
  timerCallback?.();
  assert.equal(sockets.length, 1);
});

test('refresh requested during an in-flight notification load runs once more', async () => {
  let resolveFirst;
  let calls = 0;
  const refresh = createSerializedRefresh(() => {
    calls += 1;
    if (calls === 1) return new Promise((resolve) => { resolveFirst = resolve; });
    return Promise.resolve();
  });

  const initial = refresh.run();
  const invalidation = refresh.run();
  assert.equal(calls, 1);
  resolveFirst();
  await Promise.all([initial, invalidation]);
  assert.equal(calls, 2);

  await refresh.run();
  assert.equal(calls, 3);
  refresh.stop();
  await refresh.run();
  assert.equal(calls, 3);
});

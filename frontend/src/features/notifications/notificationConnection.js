// @ts-check

/**
 * One same-origin notification socket per signed-in application shell.
 * Durable state is reconciled over REST whenever a socket opens again.
 * @param {{onEvent: (event: NotificationEvent) => void, onState: (state: string) => void, onReconnect: () => void, url?: string, socketFactory?: (url: string) => WebSocket, random?: () => number, schedule?: typeof setTimeout, cancel?: typeof clearTimeout}} options
 */
export function createNotificationConnection(options) {
  const socketUrl = options.url || `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/events`;
  const socketFactory = options.socketFactory || ((url) => new WebSocket(url));
  const random = options.random || Math.random;
  const schedule = options.schedule || setTimeout;
  const cancel = options.cancel || clearTimeout;
  const seen = new Set();
  let socket = /** @type {WebSocket|null} */ (null);
  let timer = /** @type {ReturnType<typeof setTimeout>|null} */ (null);
  let stopped = false;
  let attempt = 0;

  function connect() {
    if (stopped) return;
    options.onState(attempt === 0 ? 'connecting' : 'reconnecting');
    let next;
    try {
      next = socketFactory(socketUrl);
    } catch {
      retry();
      return;
    }
    socket = next;
    next.onopen = () => {
      if (stopped || socket !== next) return;
      attempt = 0;
      options.onState('connected');
      options.onReconnect();
    };
    next.onmessage = (message) => {
      if (stopped || socket !== next) return;
      const parsed = parseNotificationEvent(message.data);
      if (!parsed || seen.has(parsed.id)) return;
      seen.add(parsed.id);
      while (seen.size > 200) seen.delete(seen.values().next().value);
      options.onEvent(parsed);
    };
    next.onerror = () => { try { next.close(); } catch { /* close event schedules the retry */ } };
    next.onclose = () => {
      if (stopped || socket !== next) return;
      socket = null;
      retry();
    };
  }

  function retry() {
    if (stopped || timer !== null) return;
    attempt += 1;
    options.onState('reconnecting');
    const exponential = Math.min(30000, 500 * (2 ** Math.min(attempt - 1, 6)));
    const delay = Math.round(exponential * (0.8 + Math.max(0, Math.min(1, random())) * 0.4));
    timer = schedule(() => { timer = null; connect(); }, delay);
  }

  connect();
  return () => {
    if (stopped) return;
    stopped = true;
    if (timer !== null) cancel(timer);
    timer = null;
    const current = socket;
    socket = null;
    if (current && current.readyState < 2) current.close(1000, 'Session ended');
    options.onState('offline');
  };
}

/** @typedef {{type:'notification.created', id:string, occurred_at:string, data:{notification_id:number, incident_id:number|null, alert_id:number|null, severity:string, message:string}}} NotificationEvent */

/** @param {unknown} value @returns {NotificationEvent|null} */
export function parseNotificationEvent(value) {
  if (typeof value !== 'string') return null;
  let payload;
  try { payload = JSON.parse(value); } catch { return null; }
  if (!payload || typeof payload !== 'object' || payload.type !== 'notification.created') return null;
  const data = payload.data;
  if (!data || typeof data !== 'object' || !Number.isInteger(data.notification_id) || data.notification_id < 1) return null;
  if (typeof payload.id !== 'string' || payload.id.length < 1 || payload.id.length > 160) return null;
  if (typeof payload.occurred_at !== 'string' || !Number.isFinite(Date.parse(payload.occurred_at))) return null;
  if (!['low', 'medium', 'high', 'critical', 'unknown'].includes(data.severity)) return null;
  if (typeof data.message !== 'string' || data.message.length > 160) return null;
  if (data.incident_id !== null && !Number.isInteger(data.incident_id)) return null;
  if (data.alert_id !== null && !Number.isInteger(data.alert_id)) return null;
  return /** @type {NotificationEvent} */ (payload);
}

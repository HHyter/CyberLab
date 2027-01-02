// @ts-check
import { Bell, CheckCheck, Volume2, VolumeX, X } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { createNotificationConnection } from './notificationConnection.js';
import { createSerializedRefresh } from './serializedRefresh.js';

/** @typedef {{id:number,kind:string,severity:string,message:string,incident_id:number|null,alert_id:number|null,created_at:string,read_at:string|null}} NotificationRecord */
/** @typedef {{items:NotificationRecord[],total:number,unread_count:number,page:number,page_size:number}} NotificationPage */

/** @param {{userId:number,navigate:(path:string)=>void}} props */
export default function NotificationCenter({ userId, navigate }) {
  const [items, setItems] = useState(/** @type {NotificationRecord[]} */ ([]));
  const [unread, setUnread] = useState(0);
  const [preferences, setPreferences] = useState(/** @type {{min_severity:string,sound_enabled:boolean}} */ ({ min_severity: 'low', sound_enabled: false }));
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState('connecting');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(() => /** @type {Set<number>} */ (new Set()));
  const [toast, setToast] = useState(/** @type {{id:string,message:string,incident_id:number|null,alert_id:number|null}|null} */ (null));
  const buttonRef = useRef(/** @type {HTMLButtonElement|null} */ (null));
  const panelRef = useRef(/** @type {HTMLElement|null} */ (null));
  const refreshRef = useRef(/** @type {{run:()=>Promise<void>,stop:()=>void}|null} */ (null));
  const audioRef = useRef(/** @type {AudioContext|null} */ (null));
  const soundEnabledRef = useRef(preferences.sound_enabled);

  useEffect(() => { soundEnabledRef.current = preferences.sound_enabled; }, [preferences.sound_enabled]);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    try {
      const [page, prefs] = await Promise.all([
        api('/api/v1/notifications?page=1&page_size=12', { signal }),
        api('/api/v1/notification-preferences', { signal }),
      ]);
      if (signal?.aborted) return;
      const data = /** @type {NotificationPage} */ (page);
      setItems(data.items);
      setUnread(data.unread_count);
      setPreferences(/** @type {{min_severity:string,sound_enabled:boolean}} */ (prefs));
      setError('');
    } catch (reason) {
      if (!signal?.aborted) setError(reason instanceof Error ? reason.message : 'Notifications could not be loaded.');
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const refresh = createSerializedRefresh(() => load(controller.signal));
    refreshRef.current = refresh;
    void refresh.run();
    const disconnect = createNotificationConnection({
      onState: setStatus,
      onReconnect: () => { void refresh.run(); },
      onEvent: (event) => {
        setToast({ id: event.id, message: event.data.message, incident_id: event.data.incident_id, alert_id: event.data.alert_id });
        void refresh.run();
        if (soundEnabledRef.current && audioRef.current) {
          try {
            const oscillator = audioRef.current.createOscillator();
            const gain = audioRef.current.createGain();
            oscillator.frequency.value = 660;
            gain.gain.value = 0.035;
            oscillator.connect(gain);
            gain.connect(audioRef.current.destination);
            oscillator.start();
            oscillator.stop(audioRef.current.currentTime + 0.09);
          } catch { /* Audio is optional; the notification remains visible. */ }
        }
      },
    });
    return () => {
      controller.abort();
      refresh.stop();
      if (refreshRef.current === refresh) refreshRef.current = null;
      disconnect();
    };
    // The component is keyed by the authenticated user, so session changes recreate the socket.
  }, [userId, load]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 6000);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (!open) return undefined;
    const closeOnEscape = (/** @type {KeyboardEvent} */ event) => {
      if (event.key === 'Escape') { setOpen(false); buttonRef.current?.focus(); }
    };
    document.addEventListener('keydown', closeOnEscape);
    return () => document.removeEventListener('keydown', closeOnEscape);
  }, [open]);

  const markRead = useCallback(/** @param {number} id */ async (id) => {
    if (busy.has(id)) return;
    setBusy((current) => new Set(current).add(id));
    try {
      await api(`/api/v1/notifications/${id}/read`, { method: 'POST' });
      if (refreshRef.current) await refreshRef.current.run();
      else await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Notification could not be marked read.');
    } finally {
      setBusy((current) => { const next = new Set(current); next.delete(id); return next; });
    }
  }, [busy, load]);

  async function markAllRead() {
    if (busy.has(0)) return;
    setBusy((current) => new Set(current).add(0));
    try {
      await api('/api/v1/notifications/read-all', { method: 'POST' });
      if (refreshRef.current) await refreshRef.current.run();
      else await load();
    }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Notifications could not be marked read.'); }
    finally { setBusy((current) => { const next = new Set(current); next.delete(0); return next; }); }
  }

  /** @param {'min_severity'|'sound_enabled'} key @param {string|boolean} value */
  async function updatePreference(key, value) {
    try {
      const result = await api('/api/v1/notification-preferences', { method: 'PATCH', body: JSON.stringify({ [key]: value }) });
      setPreferences(/** @type {{min_severity:string,sound_enabled:boolean}} */ (result));
      if (key === 'sound_enabled' && value === true && typeof AudioContext !== 'undefined') {
        audioRef.current = new AudioContext();
        if (audioRef.current.state === 'suspended') await audioRef.current.resume();
      }
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Preferences could not be saved.'); }
  }

  /** @param {{incident_id:number|null,alert_id:number|null}} item */
  function openRelated(item) {
    setOpen(false);
    if (item.incident_id) navigate(`/incidents?incident_id=${item.incident_id}`);
    else if (item.alert_id) navigate(`/alerts?alert_id=${item.alert_id}`);
  }

  return (
    <div className="notification-center">
      <button ref={buttonRef} className="slice-icon-button notification-trigger" type="button" aria-label={`Notifications, ${unread} unread`} aria-expanded={open} aria-controls="notification-panel" onClick={() => setOpen((value) => !value)}>
        <Bell size={17} aria-hidden="true" />{unread > 0 && <span className="notification-count" aria-hidden="true">{unread > 99 ? '99+' : unread}</span>}
      </button>
      {open && <section ref={panelRef} id="notification-panel" className="notification-panel" role="dialog" aria-label="Notifications">
        <div className="notification-panel-heading"><div><h2>Notifications</h2><p aria-live="polite">{status === 'connected' ? 'Live updates connected' : status === 'reconnecting' ? 'Reconnecting; history remains available' : 'Live updates offline'}</p><p className="notification-help">New notifications appear when an incident is created. Alerts without an incident do not appear here.</p></div><button className="notification-close" type="button" aria-label="Close notifications" onClick={() => { setOpen(false); buttonRef.current?.focus(); }}><X size={16} aria-hidden="true" /></button></div>
        <div className="notification-toolbar"><label>Minimum severity<select value={preferences.min_severity} onChange={(event) => void updatePreference('min_severity', event.target.value)}><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label><label className="notification-sound"><input type="checkbox" checked={preferences.sound_enabled} onChange={(event) => void updatePreference('sound_enabled', event.target.checked)} />{preferences.sound_enabled ? <Volume2 size={14} aria-hidden="true" /> : <VolumeX size={14} aria-hidden="true" />}Sound</label></div>
        {unread > 0 && <button className="notification-read-all" type="button" disabled={busy.has(0)} onClick={() => void markAllRead()}><CheckCheck size={14} aria-hidden="true" />Mark all as read</button>}
        {error && <p className="notification-error" role="alert">{error}</p>}
        {loading ? <p className="notification-state" role="status">Loading notifications…</p> : items.length === 0 ? <p className="notification-state">No notifications yet.</p> : <ul className="notification-list">{items.map((item) => <li key={item.id} className={item.read_at ? '' : 'is-unread'}><button type="button" className="notification-content" onClick={() => openRelated(item)}><span className={`notification-severity severity-${item.severity}`}>{item.severity}</span><span>{item.message}</span><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></button>{!item.read_at && <button className="notification-mark-read" type="button" disabled={busy.has(item.id)} aria-label={`Mark notification ${item.id} as read`} onClick={() => void markRead(item.id)}>Mark read</button>}</li>)}</ul>}
      </section>}
      {toast && <div className="notification-toast" role="status" aria-live="polite"><span>{toast.message}</span>{toast.incident_id && <button className="notification-related-link" type="button" onClick={() => { openRelated(toast); setToast(null); }}>View incident #{toast.incident_id}</button>}{!toast.incident_id && toast.alert_id && <button className="notification-related-link" type="button" onClick={() => { openRelated(toast); setToast(null); }}>View alert #{toast.alert_id}</button>}<button type="button" aria-label="Dismiss notification" onClick={() => setToast(null)}><X size={14} aria-hidden="true" /></button></div>}
    </div>
  );
}

import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { auditEntityDestination, parseAuditEntityFilter } from './auditFilters.js';

/** @param {string} value */
function displayTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

/** @type {Record<string, string>} */
const ACTION_LABELS = {
  'auth.login.success': 'Successful sign in',
  'auth.login.failure': 'Failed sign in',
  'auth.logout': 'Sign out',
  'users.create': 'Create user',
  'users.update': 'Update user',
  'users.disable': 'Disable user',
  'users.enable': 'Enable user',
  'roles.update': 'Change role permissions',
  'inventory.sync': 'Refresh provider inventory',
  'assets.create': 'Create asset',
  'assets.create_from_vm': 'Create asset from VM',
  'assets.update': 'Update asset',
  'assets.archive': 'Archive asset',
  'inventory.vm_asset.link': 'Link VM and asset',
  'inventory.vm_asset.unlink': 'Unlink VM and asset',
  'networks.create': 'Register network',
  'networks.update': 'Update network',
  'networks.delete': 'Delete network',
  'interfaces.create': 'Register VM interface',
  'interfaces.update': 'Update VM interface',
  'interfaces.delete': 'Delete VM interface',
  'ip_addresses.create': 'Register IP address',
  'ip_addresses.update': 'Update IP address',
  'ip_addresses.delete': 'Delete IP address',
  'vm_job.enqueue': 'Queue VM operation',
  'vm_job.cancel': 'Cancel queued VM operation',
};

/** @param {unknown} value @returns {unknown} */
function sanitizedDetails(value) {
  const sensitive = /password|secret|token|cookie|credential|authorization|command|stdout|stderr/i;
  if (Array.isArray(value)) return value.map((item) => sanitizedDetails(item));
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, sensitive.test(key) ? '[redacted]' : sanitizedDetails(item)]));
  }
  return value;
}

/** @param {string} action */
function actionLabel(action) { return ACTION_LABELS[action] || action.replaceAll('.', ' · ').replaceAll('_', ' '); }

/** @param {{locationSearch?:string}} props */
export default function AuditLogsPage({ locationSearch = '' }) {
  const initialEntityFilter = parseAuditEntityFilter(locationSearch);
  const [logs, setLogs] = useState(/** @type {import('../../types').AuditRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [actionInput, setActionInput] = useState('');
  const [action, setAction] = useState('');
  const [actorInput, setActorInput] = useState('');
  const [actorId, setActorId] = useState('');
  const [fromInput, setFromInput] = useState('');
  const [fromTime, setFromTime] = useState('');
  const [toInput, setToInput] = useState('');
  const [toTime, setToTime] = useState('');
  const [entityType, setEntityType] = useState(initialEntityFilter.entityType);
  const [entityIdInput, setEntityIdInput] = useState(initialEntityFilter.entityId);
  const [entityId, setEntityId] = useState(initialEntityFilter.entityId);
  const [result, setResult] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setBusy(true);
    const query = new URLSearchParams({ page: String(page), page_size: '25' });
    if (actorId) query.set('actor_id', actorId);
    if (action) query.set('action', action);
    if (entityType) query.set('entity_type', entityType);
    if (entityId) query.set('entity_id', entityId);
    if (result) query.set('result', result);
    if (fromTime) query.set('from', fromTime);
    if (toTime) query.set('to', toTime);
    try {
      const response = await api(`/api/v1/audit-logs?${query}`, { signal });
      setLogs(response.items);
      setTotal(response.total);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Audit history could not be loaded.'));
    } finally {
      if (!signal?.aborted) setBusy(false);
    }
  }, [action, actorId, entityId, entityType, fromTime, page, result, toTime]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  function applyFilters(event) {
    event.preventDefault();
    const normalizedActor = actorInput.trim();
    if (normalizedActor && (!/^\d+$/.test(normalizedActor) || Number(normalizedActor) < 1 || Number(normalizedActor) > 2147483647)) {
      setError('Actor user ID must be a positive whole number.');
      return;
    }
    const normalizedEntityId = entityIdInput.trim();
    if (normalizedEntityId.length > 128) {
      setError('Entity ID must be 128 characters or fewer.');
      return;
    }
    const fromDate = fromInput ? new Date(fromInput) : null;
    const toDate = toInput ? new Date(toInput) : null;
    if ((fromDate && Number.isNaN(fromDate.getTime())) || (toDate && Number.isNaN(toDate.getTime()))) {
      setError('Enter valid start and end times.');
      return;
    }
    if (fromDate && toDate && fromDate > toDate) {
      setError('The start time must not be later than the end time.');
      return;
    }
    setError('');
    setPage(1);
    setAction(actionInput.trim());
    setActorId(normalizedActor);
    setEntityId(normalizedEntityId);
    setFromTime(fromDate?.toISOString() || '');
    setToTime(toDate?.toISOString() || '');
  }

  const pageCount = Math.max(1, Math.ceil(total / 25));

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY RECORDS</p><h1>Audit logs</h1><p className="slice-muted">Authentication, inventory, network, asset, VM job and account events. Passwords, session tokens and provider output are not recorded.</p></div><span className="slice-count">{total} events</span></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>Audit history</h2><p>Only authorized audit readers can view these records.</p></div><button className="slice-button" onClick={() => load()} disabled={busy}>Refresh</button></div>
        <form className="slice-toolbar" onSubmit={applyFilters}>
          <label className="slice-filter">Actor user ID<input type="number" min="1" max="2147483647" step="1" value={actorInput} onChange={(event) => setActorInput(event.target.value)} placeholder="Any actor" /></label>
          <label className="slice-filter">Action<input value={actionInput} maxLength={100} onChange={(event) => setActionInput(event.target.value)} placeholder="Exact action, e.g. inventory.sync" /></label>
          <label className="slice-filter">Entity type<select value={entityType} onChange={(event) => { setPage(1); setEntityType(event.target.value); }}><option value="">All entities</option>{['authentication', 'user', 'role', 'inventory', 'virtual_machine', 'network', 'network_interface', 'ip_address', 'asset', 'vm_job', 'security_agent', 'security_alert', 'security_policy', 'incident', 'notification', 'notification_preference', 'attack_scenario', 'simulation', 'report'].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label className="slice-filter">Entity ID<input value={entityIdInput} maxLength={128} onChange={(event) => setEntityIdInput(event.target.value)} placeholder="Exact entity identifier" /></label>
          <label className="slice-filter">Result<select value={result} onChange={(event) => { setPage(1); setResult(event.target.value); }}><option value="">All results</option>{['success', 'failure', 'partial', 'accepted', 'unchanged', 'failed', 'uncertain'].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label className="slice-filter">From (local time; sent as UTC)<input type="datetime-local" value={fromInput} onChange={(event) => setFromInput(event.target.value)} /></label>
          <label className="slice-filter">To (local time; sent as UTC)<input type="datetime-local" value={toInput} onChange={(event) => setToInput(event.target.value)} /></label>
          <button className="slice-button" type="submit">Apply filters</button>
        </form>
        {busy && !logs.length ? <div className="slice-state" role="status">Loading audit history…</div> : logs.length === 0 ? <div className="slice-state">No matching audit events.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Result</th><th>Details</th></tr></thead><tbody>{logs.map((log) => { const details = sanitizedDetails(log.details_json || {}); const entries = /** @type {[string, unknown][]} */ (details && typeof details === 'object' && !Array.isArray(details) ? Object.entries(details) : [['details', details]]); const destination = auditEntityDestination(log.entity_type, log.entity_id); return <tr key={log.id}><td>{displayTime(log.created_at)}</td><td>{log.actor_username || (log.actor_id ? `User #${log.actor_id}` : 'System')}</td><td><strong>{actionLabel(log.action)}</strong><small className="slice-subline"><code>{log.action}</code></small><small className="slice-subline">Request {log.request_id || '—'}</small></td><td>{destination ? <a className="slice-link" href={destination}>{log.entity_type} · {log.entity_id}</a> : <>{log.entity_type}{log.entity_id ? ` · ${log.entity_id}` : ''}</>}</td><td><span className={`slice-status ${log.result === 'success' ? 'is-active' : 'is-disabled'}`}>{log.result}</span></td><td><details className="slice-audit-details"><summary>View structured details</summary><dl className="slice-definition">{entries.map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{typeof value === 'string' ? value : JSON.stringify(value)}</dd></div>)}</dl><details><summary>Sanitized technical JSON</summary><pre>{JSON.stringify(details, null, 2).slice(0, 4000)}</pre></details></details></td></tr>;})}</tbody></table></div>}
        <div className="slice-pagination"><span>{total} records</span><div><button className="slice-button" disabled={page <= 1 || busy} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {pageCount}</span><button className="slice-button" disabled={page >= pageCount || busy} onClick={() => setPage((current) => Math.min(pageCount, current + 1))}>Next</button></div></div>
      </section>
    </div>
  );
}

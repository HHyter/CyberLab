import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';

/** @param {string} value */
function displayTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function AuditLogsPage() {
  const [logs, setLogs] = useState(/** @type {import('../../types').AuditRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [actionInput, setActionInput] = useState('');
  const [action, setAction] = useState('');
  const [entityType, setEntityType] = useState('');
  const [result, setResult] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setBusy(true);
    const query = new URLSearchParams({ page: String(page), page_size: '25' });
    if (action) query.set('action', action);
    if (entityType) query.set('entity_type', entityType);
    if (result) query.set('result', result);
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
  }, [action, entityType, page, result]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  function applyFilters(event) {
    event.preventDefault();
    setPage(1);
    setAction(actionInput.trim());
  }

  const pageCount = Math.max(1, Math.ceil(total / 25));

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY RECORDS</p><h1>Audit logs</h1><p className="slice-muted">Authentication, inventory, asset, VM job and account events. Passwords, session tokens and provider output are not recorded.</p></div><span className="slice-count">{total} events</span></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>Audit history</h2><p>Only authorized audit readers can view these records.</p></div><button className="slice-button" onClick={() => load()} disabled={busy}>Refresh</button></div>
        <form className="slice-toolbar" onSubmit={applyFilters}>
          <label className="slice-filter">Action<input value={actionInput} maxLength={100} onChange={(event) => setActionInput(event.target.value)} placeholder="Exact action, e.g. inventory.sync" /></label>
          <label className="slice-filter">Entity type<select value={entityType} onChange={(event) => { setPage(1); setEntityType(event.target.value); }}><option value="">All entities</option>{['authentication', 'user', 'role', 'inventory', 'virtual_machine', 'asset', 'vm_job'].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label className="slice-filter">Result<select value={result} onChange={(event) => { setPage(1); setResult(event.target.value); }}><option value="">All results</option>{['success', 'failure', 'partial', 'accepted', 'unchanged', 'failed', 'uncertain'].map((item) => <option key={item}>{item}</option>)}</select></label>
          <button className="slice-button" type="submit">Apply filters</button>
        </form>
        {busy && !logs.length ? <div className="slice-state" role="status">Loading audit history…</div> : logs.length === 0 ? <div className="slice-state">No matching audit events.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Result</th><th>Details</th></tr></thead><tbody>{logs.map((log) => <tr key={log.id}><td>{displayTime(log.created_at)}</td><td>{log.actor_id ?? 'System'}</td><td><code>{log.action}</code><small className="slice-subline">Request {log.request_id?.slice(0, 8) || '—'}</small></td><td>{log.entity_type}{log.entity_id ? ` · ${log.entity_id}` : ''}</td><td><span className={`slice-status ${log.result === 'success' ? 'is-active' : 'is-disabled'}`}>{log.result}</span></td><td><code>{JSON.stringify(log.details_json || {}).slice(0, 500)}</code></td></tr>)}</tbody></table></div>}
        <div className="slice-pagination"><span>{total} records</span><div><button className="slice-button" disabled={page <= 1 || busy} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {pageCount}</span><button className="slice-button" disabled={page >= pageCount || busy} onClick={() => setPage((current) => Math.min(pageCount, current + 1))}>Next</button></div></div>
      </section>
    </div>
  );
}

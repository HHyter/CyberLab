import { useEffect, useState } from 'react';
import { api } from '../../services/api.js';

function displayTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function AuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    api('/api/v1/audit-logs?page=1&page_size=100')
      .then((result) => setLogs(result.items))
      .catch((reason) => setError(reason.message))
      .finally(() => setBusy(false));
  }, []);

  if (busy) return <div className="slice-state">Loading audit history…</div>;
  if (error) return <div className="slice-alert" role="alert">{error}</div>;

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY RECORDS</p><h1>Audit logs</h1><p className="slice-muted">Authentication and user-management events. Passwords and session tokens are never recorded.</p></div></header>
      <section className="slice-panel">
        {logs.length === 0 ? <div className="slice-state">No audit events recorded yet.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Time (UTC)</th><th>Actor</th><th>Action</th><th>Entity</th><th>Result</th><th>Details</th></tr></thead><tbody>{logs.map((log) => <tr key={log.id}><td>{displayTime(log.created_at)}</td><td>{log.actor_id ?? 'Anonymous'}</td><td><code>{log.action}</code></td><td>{log.entity_type}{log.entity_id ? ` · ${log.entity_id}` : ''}</td><td><span className={`slice-status ${log.result === 'success' ? 'is-active' : 'is-disabled'}`}>{log.result}</span></td><td><code>{JSON.stringify(log.details_json || {})}</code></td></tr>)}</tbody></table></div>}
      </section>
    </div>
  );
}

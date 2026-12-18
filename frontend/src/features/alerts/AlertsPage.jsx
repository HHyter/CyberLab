import { useState } from 'react';
import { Bell, ShieldAlert } from 'lucide-react';
/** @typedef {import('../../types').LegacyAlertRecord} LegacyAlertRecord */

/** @param {{alerts: LegacyAlertRecord[], source?: import('../../types').LegacyAlertSource, busy: string, canTriage: boolean, onAcknowledge: (id: number | string) => Promise<void>}} props */
function AlertsPage({ alerts, source, busy, canTriage, onAcknowledge }) {
  const [filter, setFilter] = useState('all');
  const visible = alerts.filter((item) => filter === 'all' || item.status === filter);
  const open = source?.open ?? alerts.filter((item) => item.status === 'open').length;
  const total = source?.total ?? alerts.length;
  const lastTime = source?.last_received_at ? new Date(source.last_received_at) : null;
  const sourceLabel = source?.source_status === 'not_configured'
    ? 'No security event source is configured.'
    : source?.source_status === 'configured_unverified'
      ? 'An ingest credential is configured, but source connectivity is not checked by this application.'
      : 'Security source status is unknown.';
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY EVENTS</p><h1>Security alerts</h1><p className="slice-muted">Stored PostgreSQL alert records. An empty list does not mean the environment is secure.</p></div><span className="slice-count">{total} recorded alerts</span></header>
    <section className="slice-stats"><article className="slice-stat"><span className="slice-stat-icon"><Bell size={18} aria-hidden="true" /></span><span className="slice-muted">Open alerts</span><strong>{open}</strong><small>{total} stored records</small></article><article className="slice-stat"><span className="slice-stat-icon"><ShieldAlert size={18} aria-hidden="true" /></span><span className="slice-muted">Source status</span><strong>{source?.source_status === 'configured_unverified' ? 'Unverified' : source?.source_status === 'not_configured' ? 'Not configured' : 'Unknown'}</strong><small>{sourceLabel}</small></article><article className="slice-stat"><span className="slice-stat-icon"><Bell size={18} aria-hidden="true" /></span><span className="slice-muted">Latest stored event</span><strong>{lastTime ? lastTime.toLocaleDateString() : 'None'}</strong><small>{lastTime ? lastTime.toLocaleTimeString() : 'No alert event has been recorded'}</small></article></section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Alert records</h2><p>{sourceLabel} The API does not verify a live Wazuh connection.</p></div></div>
      <div className="slice-toolbar"><div className="slice-row-actions" role="group" aria-label="Filter alert records"><button className="slice-button" aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>All ({alerts.length})</button><button className="slice-button" aria-pressed={filter === 'open'} onClick={() => setFilter('open')}>Open ({alerts.filter((item) => item.status === 'open').length})</button><button className="slice-button" aria-pressed={filter === 'acknowledged'} onClick={() => setFilter('acknowledged')}>Acknowledged</button></div></div>
      {visible.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Level</th><th>Event</th><th>Agent / source IP</th><th>Rule</th><th>Created</th><th>Status</th><th>Action</th></tr></thead><tbody>{visible.map((alert) => <tr key={alert.id}><td>{alert.level}</td><td><strong>{alert.description}</strong><small className="slice-subline">{alert.source}</small></td><td>{alert.agent}<small className="slice-subline">{alert.source_ip || 'No source IP'}</small></td><td>{alert.rule_id}</td><td>{new Date(alert.created_at).toLocaleString()}</td><td><span className={`slice-status ${alert.status === 'open' ? 'is-disabled' : 'is-active'}`}>{alert.status}</span></td><td>{canTriage && alert.status === 'open' ? <button className="slice-link" disabled={busy === `alert-${alert.id}`} onClick={() => onAcknowledge(alert.id)}>{busy === `alert-${alert.id}` ? 'Saving…' : 'Acknowledge'}</button> : <span className="slice-muted">{canTriage ? '—' : 'Read only'}</span>}</td></tr>)}</tbody></table></div> : <p className="slice-state">{total === 0 ? 'No alert records have been received.' : 'No alert records match this filter.'}</p>}
    </section>
    <div className="slice-inline-note"><ShieldAlert size={16} aria-hidden="true" /><span>Data freshness is indicated by the latest stored event timestamp above. Connectivity and source health are not actively probed. Ingest endpoint is <code>POST /api/alerts/ingest</code>; secrets are not displayed.</span></div>
  </div>;
}

export default AlertsPage;

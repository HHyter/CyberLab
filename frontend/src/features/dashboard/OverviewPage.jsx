import { useCallback, useEffect, useState } from 'react';
import { Activity, Bell, Boxes, Cpu, FileClock, Server, ShieldCheck } from 'lucide-react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';

/** @param {{icon: import('lucide-react').LucideIcon, label: string, value: string | number, detail: string, onClick?: () => void}} props */
function Stat({ icon: Icon, label, value, detail, onClick }) {
  const content = <><span className="slice-stat-icon"><Icon size={18} aria-hidden="true" focusable="false" /></span><span className="slice-muted">{label}</span><strong>{value}</strong><small>{detail}</small></>;
  return onClick ? <button type="button" className="slice-stat slice-stat-button" onClick={onClick}>{content}</button> : <article className="slice-stat">{content}</article>;
}

/** @param {{permissions: string[], navigate: (path: string) => void}} props */
export default function OverviewPage({ permissions, navigate }) {
  const [data, setData] = useState(/** @type {import('../../types').DashboardSummary | null} */ (null));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setBusy(true);
    try {
      const result = await api('/api/v1/dashboard', { signal });
      setData(result);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Dashboard data could not be loaded.'));
    } finally { if (!signal?.aborted) setBusy(false); }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load, refreshKey]);

  if (busy && !data) return <div className="slice-state" role="status">Loading persisted infrastructure summary…</div>;
  if (error && !data) return <div className="slice-page"><div className="slice-alert" role="alert">{error}</div><button className="slice-button" onClick={() => setRefreshKey((value) => value + 1)}>Retry</button></div>;
  if (!data) return <div className="slice-alert" role="alert">Dashboard data is unavailable.</div>;
  const metrics = data.resources;
  const canReadAudit = permissions.includes('audit:read');
  const canReadAlerts = permissions.includes('security:raw:read');
  const canReadSecuritySummary = permissions.includes('security:summary:read');
  const canReadJobs = permissions.includes('jobs:read');
  const alertSourceLabel = ({
    not_configured: 'No security source configured',
    configured_unverified: 'Configured; connectivity unverified',
    healthy: 'Collector checkpoint healthy',
    degraded: 'Security source is degraded',
    stale: 'Security source data is stale',
    gap: 'A security source gap was detected',
    unknown: 'Security source status is unknown',
    restricted: 'Security summary is restricted by role permissions',
  })[data.alerts.source_status] || 'Security source status is unknown';

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">OPERATIONS SUMMARY</p><h1>Overview</h1><p className="slice-muted">Inventory counts are from PostgreSQL. Host utilization is measured on this Windows host at the timestamp shown. No historical metrics are inferred.</p></div><div className="slice-heading-actions"><span className="slice-source">{data.source}</span><button className="slice-button" onClick={() => setRefreshKey((value) => value + 1)} disabled={busy}>{busy ? 'Refreshing…' : 'Refresh summary'}</button></div></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    <div className="slice-stats">
      <Stat icon={Server} label="Discovered VMs" value={data.vms.total} detail={`${data.vms.running} running · ${data.vms.stopped} stopped · ${data.vms.suspended} suspended · ${data.vms.unknown + data.vms.unavailable} unknown / unavailable · ${data.vms.stale} stale`} onClick={() => navigate('/vms')} />
      <Stat icon={Boxes} label="Active assets" value={data.assets.total} detail={`${data.assets.linked} linked · ${data.assets.unlinked} unlinked`} onClick={() => navigate('/assets')} />
      <Stat icon={Cpu} label="Host CPU" value={metrics.cpu_percent == null ? 'Unavailable' : `${metrics.cpu_percent}%`} detail={`Windows host · ${metrics.logical_cpu_count ?? 'Unknown'} logical CPUs`} onClick={() => navigate('/resources')} />
      <Stat icon={Activity} label="Host memory" value={metrics.memory_percent == null ? 'Unavailable' : `${metrics.memory_percent}% used`} detail={metrics.memory_used_gb == null ? 'Measurement unavailable' : `${metrics.memory_used_gb} / ${metrics.memory_total_gb ?? 'Unknown'} GB · ${metrics.memory_available_gb ?? 'Unknown'} GB available`} onClick={() => navigate('/resources')} />
      <Stat icon={ShieldCheck} label="Hypervisors available" value={`${data.hypervisors.filter((item) => item.available).length} / ${data.hypervisors.length}`} detail={data.hypervisors.length ? data.hypervisors.map((item) => `${item.provider}: ${item.available ? 'available' : 'unavailable'}`).join(' · ') : 'No provider status stored'} onClick={() => navigate('/vms')} />
      <Stat icon={Bell} label="Recorded Wazuh events" value={data.alerts.visible ? data.alerts.total ?? 0 : 'Restricted'} detail={data.alerts.visible ? `${data.alerts.open ?? 0} open · ${alertSourceLabel}; zero events does not establish security` : alertSourceLabel} onClick={canReadAlerts ? () => navigate('/alerts') : undefined} />
      {canReadSecuritySummary && data.incidents && <Stat icon={ShieldCheck} label="Open incidents" value={data.incidents.open} detail={`${data.incidents.investigating} investigating · ${data.incidents.total} total`} onClick={() => navigate('/incidents')} />}
      <Stat icon={FileClock} label="Failed VM jobs" value={data.jobs_failed} detail={`${data.jobs_uncertain} uncertain · uncertain operations are never retried automatically`} onClick={canReadJobs ? () => navigate('/jobs') : undefined} />
      <Stat icon={Activity} label="Project volume" value={metrics.storage_total_gb == null ? 'Unavailable' : `${metrics.storage_available_gb} GB available`} detail={metrics.storage_used_gb == null ? 'Storage measurement unavailable' : `${metrics.storage_used_gb} / ${metrics.storage_total_gb} GB used`} onClick={() => navigate('/resources')} />
    </div>

    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>VM inventory by observed state</h2><p>Stored provider observations may be stale. Unknown values are not converted to stopped.</p></div><button className="slice-link" onClick={() => navigate('/vms')}>Open virtual machines</button></div><div className="slice-state-chips">{[['Running', data.vms.running], ['Stopped', data.vms.stopped], ['Paused', data.vms.paused], ['Suspended', data.vms.suspended], ['Transitioning', data.vms.transitioning], ['Unknown', data.vms.unknown], ['Unavailable', data.vms.unavailable], ['Stale', data.vms.stale]].map(([label, value]) => <span key={label}><strong>{value}</strong>{label}</span>)}</div></section>

    <div className="slice-two-column">
      <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Recent VM jobs</h2><p>Read-only job history from PostgreSQL.</p></div>{canReadJobs && <button className="slice-link" onClick={() => navigate('/jobs')}>Open jobs</button>}</div>{data.recent_jobs.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Virtual machine</th><th>Provider</th><th>Operation</th><th>Status</th><th>Created</th></tr></thead><tbody>{data.recent_jobs.map((job) => <tr key={job.id}><td><button className="slice-link" onClick={() => navigate(`/vms/${job.vm_id}`)}>{job.vm_name}</button><small className="slice-subline">{job.vm_id}</small></td><td>{job.provider}</td><td>{job.action.replaceAll('_', ' ')}</td><td>{job.status}</td><td>{new Date(job.created_at).toLocaleString()}</td></tr>)}</tbody></table></div> : <p className="slice-state">No VM jobs are recorded.</p>}</section>
      {canReadAudit && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Recent audit activity</h2><p>Visible only to accounts with audit access.</p></div><button className="slice-link" onClick={() => navigate('/audit')}>Open audit logs</button></div>{data.recent_activity.length ? <div className="slice-activity-list">{data.recent_activity.map((item) => <article key={item.id}><div><strong>{item.action.replaceAll('.', ' · ')}</strong><small>{item.actor_username || 'System'} · {item.entity_type} · {item.result}</small></div><time>{new Date(item.created_at).toLocaleString()}</time></article>)}</div> : <p className="slice-state">No audit activity is recorded.</p>}</section>}
    </div>
    {canReadSecuritySummary && data.alerts.visible && data.alerts.by_severity && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Wazuh event activity</h2><p>Category totals separate security events, Wazuh service status, and unclassified records. Severity and daily totals include all persisted Wazuh events.</p></div>{canReadAlerts && <button className="slice-link" onClick={() => navigate('/alerts')}>Open alerts</button>}</div>{data.alerts.by_category && <><div className="slice-state-chips" aria-label="Persisted Wazuh events by category">{Object.entries(data.alerts.by_category).map(([category, count]) => <span key={category}><strong>{count}</strong>{category === 'security_event' ? 'Security events' : category === 'system_status' ? 'System status' : 'Unclassified'}</span>)}</div>{canReadAlerts && <div className="slice-row-actions" role="group" aria-label="Filter alerts by event category">{Object.entries(data.alerts.by_category).map(([category, count]) => { const label = category === 'security_event' ? 'Security events' : category === 'system_status' ? 'System status' : 'Unclassified'; return <button key={category} type="button" className="slice-link" aria-label={`View ${label} alerts (${count})`} onClick={() => navigate(`/alerts?event_category=${encodeURIComponent(category)}`)}>View {label}</button>; })}</div>}</>}<div className="slice-state-chips">{Object.entries(data.alerts.by_severity).map(([severity, count]) => <span key={severity}><strong>{count}</strong>{severity}</span>)}</div><div className="slice-table-wrap"><table className="slice-table"><caption className="slice-muted">Daily persisted Wazuh event totals (UTC)</caption><thead><tr><th scope="col">UTC date</th><th scope="col">Events</th></tr></thead><tbody>{data.alerts.by_day.map((item) => <tr key={item.day}><th scope="row">{new Date(`${item.day}T00:00:00Z`).toLocaleDateString()}</th><td>{item.total}</td></tr>)}</tbody></table></div></section>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Data sources and collection</h2><p>Current readings only; they do not confirm network reachability or security coverage.</p></div></div><dl className="slice-definition">{canReadSecuritySummary && data.alerts.visible && <div><dt>Security source</dt><dd>{alertSourceLabel}. Last persisted alert: {data.alerts.last_received_at ? new Date(data.alerts.last_received_at).toLocaleString() : 'none recorded'}.</dd></div>}<div><dt>Host measurement</dt><dd>{metrics.captured_at ? new Date(metrics.captured_at).toLocaleString() : 'No measurement timestamp'} · {metrics.cpu_percent == null ? 'CPU unavailable' : `CPU ${metrics.cpu_percent}%`} · {metrics.memory_percent == null ? 'memory unavailable' : `memory ${metrics.memory_percent}%`}</dd></div><div><dt>VM inventory</dt><dd>Persisted observations from configured hypervisor providers. Provider refresh is a separate operation.</dd></div></dl></section>
  </div>;
}

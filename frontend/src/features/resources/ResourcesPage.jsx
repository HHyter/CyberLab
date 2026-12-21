import { useCallback, useEffect, useState } from 'react';
import { Activity, Cpu, HardDrive, MemoryStick, Server } from 'lucide-react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';

/** @param {number | null} value @param {string} suffix */
function metric(value, suffix = '') { return value == null ? 'Unknown' : `${value}${suffix}`; }

/** @param {{navigate: (path: string) => void}} props */
export default function ResourcesPage({ navigate }) {
  const [data, setData] = useState(/** @type {import('../../types').HostMonitoringRecord | null} */ (null));
  const [history, setHistory] = useState(/** @type {import('../../types').ResourceMetricHistoryRecord | null} */ (null));
  const [page, setPage] = useState(1);
  const [refreshKey, setRefreshKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [historyError, setHistoryError] = useState('');
  const pageSize = 25;

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const [result, historyResult] = await Promise.allSettled([
        api(/** @type {string} */ (`/api/v1/monitoring/host?page=${page}&page_size=${pageSize}`), { signal }),
        api('/api/v1/monitoring/history?hours=24', { signal }),
      ]);
      if (result.status === 'rejected') throw result.reason;
      setData(/** @type {import('../../types').HostMonitoringRecord} */ (result.value));
      setError('');
      if (historyResult.status === 'fulfilled') {
        setHistory(/** @type {import('../../types').ResourceMetricHistoryRecord} */ (historyResult.value));
        setHistoryError('');
      } else if (!isAbortError(historyResult.reason)) {
        setHistory(null);
        setHistoryError(errorMessage(historyResult.reason, 'Persisted resource history could not be loaded.'));
      }
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Host resources could not be loaded.'));
    } finally { if (!signal?.aborted) setLoading(false); }
  }, [page]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load, refreshKey]);

  if (loading && !data) return <div className="slice-state" role="status">Measuring host resources and reading PostgreSQL inventory…</div>;
  if (error && !data) return <div className="slice-page"><div className="slice-alert" role="alert">{error}</div><button className="slice-button" onClick={() => setRefreshKey((value) => value + 1)}>Retry</button></div>;
  if (!data) return <div className="slice-alert" role="alert">Host resource data is unavailable.</div>;
  const inventory = data.inventory;
  /** @param {number} known @param {number} total */
  const countText = (known, total) => `${known} of ${total} records have known configuration`;
  /** @param {number | null} value @param {string} [unit] */
  const displayKnown = (value, unit = '') => value == null ? 'Unknown' : `${value.toLocaleString()}${unit}`;
  const pageCount = Math.max(1, Math.ceil(data.total_vms / pageSize));

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">HOST AND VM CAPACITY</p><h1>Host resources</h1><p className="slice-muted">Host utilization is measured locally. VM allocations come from the same PostgreSQL inventory used by Overview and Virtual machines.</p></div><div className="slice-heading-actions"><span className="slice-source">Captured {new Date(data.captured_at).toLocaleString()}</span><button className="slice-button" onClick={() => setRefreshKey((value) => value + 1)} disabled={loading}>{loading ? 'Measuring…' : 'Refresh measurements'}</button></div></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    <section className="slice-stats">
      <article className="slice-stat"><span className="slice-stat-icon"><Cpu size={18} aria-hidden="true" /></span><span className="slice-muted">Windows host CPU</span><strong>{metric(data.cpu_percent, '%')}</strong><small>{metric(data.logical_cpu_count)} logical CPUs · point-in-time reading</small></article>
      <article className="slice-stat"><span className="slice-stat-icon"><MemoryStick size={18} aria-hidden="true" /></span><span className="slice-muted">Host memory</span><strong>{metric(data.memory_percent, '% used')}</strong><small>{metric(data.memory_used_gb, ' GB')} used · {metric(data.memory_available_gb, ' GB')} available · {metric(data.memory_total_gb, ' GB')} total</small></article>
      <article className="slice-stat"><span className="slice-stat-icon"><HardDrive size={18} aria-hidden="true" /></span><span className="slice-muted">CyberLab project volume</span><strong>{metric(data.storage_available_gb, ' GB available')}</strong><small>{metric(data.storage_used_gb, ' GB')} used · {metric(data.storage_total_gb, ' GB')} total</small></article>
      <article className="slice-stat"><span className="slice-stat-icon"><Server size={18} aria-hidden="true" /></span><span className="slice-muted">Discovered VMs</span><strong>{inventory.discovered_vms}</strong><small>{inventory.observed_running_vms} observed running · {inventory.fresh_running_vms} not marked stale</small></article>
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Configured VM resource allocation</h2><p>Configuration totals are not guest runtime utilization. A blank value means its capacity is not known.</p></div><button className="slice-link" onClick={() => navigate('/vms')}>Open VM inventory</button></div>
      <div className="slice-resource-summary">
        <article><span>Known configured vCPU</span><strong>{displayKnown(inventory.known_configured_vcpu)}</strong><small>{countText(inventory.vms_with_vcpu, inventory.discovered_vms)}</small></article>
        <article><span>Known configured RAM</span><strong>{inventory.known_configured_ram_mb == null ? 'Unknown' : `${(inventory.known_configured_ram_mb / 1024).toFixed(1)} GB`}</strong><small>{countText(inventory.vms_with_ram, inventory.discovered_vms)} · {inventory.known_configured_ram_mb == null ? 'no resource values have been provided' : `${inventory.known_configured_ram_mb.toLocaleString()} MB known`}</small></article>
        <article><span>Known configured storage</span><strong>{displayKnown(inventory.known_configured_disk_gb, ' GB')}</strong><small>{countText(inventory.vms_with_disk, inventory.discovered_vms)}</small></article>
      </div>
      <div className="slice-resource-split"><div><h3>Freshly observed running configuration</h3><p>Known configured values for VMs whose latest stored state is running and not marked stale.</p><strong>{displayKnown(inventory.fresh_running_known_vcpu, ' vCPU')}</strong><small>{inventory.fresh_running_known_ram_mb == null ? 'RAM allocation unknown' : `${(inventory.fresh_running_known_ram_mb / 1024).toFixed(1)} GB known RAM`}</small></div><div><h3>Unknown configuration coverage</h3><p>{inventory.vms_missing_vcpu} VMs missing vCPU · {inventory.vms_missing_ram} missing RAM · {inventory.vms_missing_disk} missing storage metadata.</p><strong>{inventory.discovered_vms === 0 ? 'No discovered VMs' : 'Unknown values are excluded'}</strong></div></div>
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>VM resource records</h2><p>{data.total_vms} discovered VMs · provider observations and configured values from PostgreSQL.</p></div></div>
      {data.vms.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Virtual machine</th><th>Provider</th><th>Observed state</th><th>Configured vCPU</th><th>Configured RAM</th><th>Configured storage</th><th>Observation</th></tr></thead><tbody>{data.vms.map((vm) => <tr key={vm.id}><td><button className="slice-link" onClick={() => navigate(`/vms/${vm.id}`)}>{vm.display_name || vm.name}</button></td><td>{vm.provider}</td><td>{vm.observed_status}{vm.stale ? ' · stale' : ''}</td><td>{metric(vm.cpu_cores)}</td><td>{metric(vm.ram_mb, ' MB')}</td><td>{metric(vm.disk_gb, ' GB')}</td><td>{vm.observed_at ? new Date(vm.observed_at).toLocaleString() : 'Never observed'}</td></tr>)}</tbody></table></div> : <p className="slice-state">{data.total_vms ? 'No VM records on this page.' : 'No persisted virtual machines are available.'}</p>}
      <div className="slice-pagination"><span>Page {data.page} of {pageCount}</span><div><button className="slice-button" disabled={page <= 1 || loading} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</button><button className="slice-button" disabled={page >= pageCount || loading} onClick={() => setPage((value) => Math.min(pageCount, value + 1))}>Next</button></div></div>
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Hypervisor availability</h2><p>Stored last detection results. This view does not execute lifecycle operations.</p></div></div>{data.hypervisors.length ? <div className="slice-provider-grid">{data.hypervisors.map((item) => <article className="slice-provider-card" key={item.provider}><span className={`slice-status ${item.available ? 'is-active' : 'is-disabled'}`}>{item.available ? 'Available' : 'Unavailable'}</span><strong>{item.provider}</strong><small>Checked {item.last_checked_at ? new Date(item.last_checked_at).toLocaleString() : 'never'}</small>{item.last_error_code && <small>Diagnostic: {item.last_error_code}</small>}</article>)}</div> : <p className="slice-state">No provider availability has been stored yet.</p>}</section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Persisted host resource history</h2><p>PostgreSQL samples from the last 24 hours. New samples are collected only when the opt-in local sampler is enabled.</p></div></div>
      {historyError && <div className="slice-alert" role="alert">{historyError}</div>}
      {!history && !historyError ? <p className="slice-state" role="status">Loading persisted measurements…</p> : history && history.items.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Sampled at</th><th>CPU</th><th>Memory</th><th>Project volume</th></tr></thead><tbody>{history.items.map((sample) => <tr key={`${sample.sampled_at}-${sample.disk_path || 'volume'}`}><td>{new Date(sample.sampled_at).toLocaleString()}</td><td>{metric(sample.cpu_pct, '%')}</td><td>{metric(sample.ram_pct, '%')}</td><td>{metric(sample.disk_pct, '%')}{sample.disk_path ? ` (${sample.disk_path})` : ''}</td></tr>)}</tbody></table><p className="slice-muted">Showing {history.items.length} of {history.total} persisted samples.</p></div> : <p className="slice-state">No persisted measurements are available yet. Current readings above are point-in-time values.</p>}
    </section>
    <div className="slice-inline-note"><Activity size={16} aria-hidden="true" /><span>Current CPU and memory readings are measured during this request. Historical samples come from PostgreSQL only when the opt-in sampler is enabled. Storage refers to the CyberLab project volume, not all host disks.</span></div>
  </div>;
}

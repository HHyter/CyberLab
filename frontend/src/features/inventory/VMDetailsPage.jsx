import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { ConfirmDialog } from '../../components/ui/Dialog.jsx';
import AssetRegistrationDialog from './AssetRegistrationDialog.jsx';
import AssetAssociationDialog from './AssetAssociationDialog.jsx';
import LifecycleControls from './LifecycleControls.jsx';
import './inventory.css';

/** @param {{vmId: number, permissions: string[], navigate: (path: string) => void}} props */
export default function VMDetailsPage({ vmId, permissions, navigate }) {
  const [vm, setVm] = useState(/** @type {import('../../types').VMRecord | null} */ (null));
  const [provider, setProvider] = useState(/** @type {import('../../types').ProviderRecord | null} */ (null));
  const [jobs, setJobs] = useState(/** @type {import('../../types').VMJobRecord[]} */ ([]));
  const [form, setForm] = useState({ display_name: '', os_type: '', criticality: 'unknown', cpu_cores: '', ram_mb: '', disk_gb: '' });
  const [editing, setEditing] = useState(false);
  const [registering, setRegistering] = useState(false);
  const [linking, setLinking] = useState(false);
  const [unlinking, setUnlinking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const canManage = permissions.includes('inventory:manage');
  const canOperate = permissions.includes('vm:operate');
  const canReadJobs = permissions.includes('jobs:read');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const [vmValue, providerValue, jobValue] = await Promise.all([
        api(`/api/v1/inventory/vms/${vmId}`, { signal }),
        api('/api/v1/hypervisors', { signal }),
        canReadJobs ? api(`/api/v1/jobs?page=1&page_size=5&vm_id=${vmId}`, { signal }) : Promise.resolve({ items: [] }),
      ]);
      const vmResult = /** @type {import('../../types').VMRecord} */ (vmValue);
      const providerResult = /** @type {{providers: import('../../types').ProviderRecord[]}} */ (providerValue);
      const jobResult = /** @type {{items: import('../../types').VMJobRecord[]}} */ (jobValue);
      setVm(vmResult);
      setForm({ display_name: vmResult.display_name || '', os_type: vmResult.os_type || '', criticality: vmResult.criticality, cpu_cores: vmResult.cpu_cores == null ? '' : String(vmResult.cpu_cores), ram_mb: vmResult.ram_mb == null ? '' : String(vmResult.ram_mb), disk_gb: vmResult.disk_gb == null ? '' : String(vmResult.disk_gb) });
      setProvider(providerResult.providers.find((item) => item.provider === vmResult.provider) || null);
      setJobs(jobResult.items);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'VM details could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [canReadJobs, vmId]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveMetadata(event) {
    event.preventDefault();
    if (!vm || busy) return;
    setBusy(true);
    setError('');
    setNotice('');
    const payload = {
      display_name: form.display_name.trim() || null,
      os_type: form.os_type.trim() || null,
      criticality: form.criticality,
      cpu_cores: form.cpu_cores === '' ? null : Number(form.cpu_cores),
      ram_mb: form.ram_mb === '' ? null : Number(form.ram_mb),
      disk_gb: form.disk_gb === '' ? null : Number(form.disk_gb),
    };
    try {
      await api(`/api/v1/inventory/vms/${vm.id}/metadata`, { method: 'PATCH', body: JSON.stringify(payload) });
      setNotice('Managed VM metadata saved. Provider observations remain unchanged.');
      setEditing(false);
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'VM metadata could not be saved.'));
    } finally { setBusy(false); }
  }

  /** @param {import('../../types').AssetRecord} asset */
  async function linkAsset(asset) {
    if (!vm) return;
    await api(`/api/v1/inventory/vms/${vm.id}/asset/${asset.id}`, { method: 'POST', body: '{}' });
    setLinking(false);
    setNotice('The asset and VM are linked.');
    await load();
  }

  async function unlinkAsset() {
    if (!vm) return;
    setBusy(true);
    try {
      await api(`/api/v1/inventory/vms/${vm.id}/asset`, { method: 'DELETE' });
      setUnlinking(false);
      setNotice('The VM and asset were unlinked. Both records remain.');
      await load();
    } catch (reason) { setError(errorMessage(reason, 'The VM and asset could not be unlinked.')); }
    finally { setBusy(false); }
  }

  if (loading && !vm) return <div className="slice-state" role="status">Loading VM details…</div>;
  if (!vm) return <div className="slice-page"><div className="slice-alert" role="alert">{error || 'VM details are unavailable.'}</div><button className="slice-button" onClick={() => load()}>Retry</button></div>;
  const name = vm.display_name || vm.name;
  const linkedAsset = vm.asset;

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">VIRTUALIZATION · VM #{vm.id}</p><h1>{name}</h1><p className="slice-muted">Provider identity and stored observation. Missing guest or configuration metadata is shown as unknown.</p></div><button className="slice-button" onClick={() => load()} disabled={loading}>Refresh details</button></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}{notice && <div className="slice-success" role="status">{notice}</div>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Provider observation</h2><p>Read-only observation; opening details never starts the VM.</p></div><span className={`slice-status ${vm.observed_status === 'running' ? 'is-active' : 'is-disabled'}`}>{vm.observed_status}{vm.stale ? ' · stale' : ''}</span></div>
      <dl className="slice-definition">
        <div><dt>Provider</dt><dd>{vm.provider} · {provider?.available ? 'available' : provider?.reason || 'availability unknown'}</dd></div>
        <div><dt>Provider identifier</dt><dd><code>{vm.identifier}</code></dd></div>
        <div><dt>VM name</dt><dd>{vm.name}</dd></div>
        <div><dt>Managed label</dt><dd>{vm.display_name || 'Not set'}</dd></div>
        <div><dt>Raw provider state</dt><dd>{vm.raw_state || 'Not supplied'}</dd></div>
        <div><dt>Observed at</dt><dd>{vm.observed_at ? new Date(vm.observed_at).toLocaleString() : 'Never observed'}</dd></div>
        <div><dt>Last seen</dt><dd>{vm.last_seen_at ? new Date(vm.last_seen_at).toLocaleString() : 'Not recorded'}</dd></div>
        <div><dt>Configured vCPU</dt><dd>{vm.cpu_cores == null ? 'Unknown' : vm.cpu_cores}</dd></div>
        <div><dt>Configured RAM</dt><dd>{vm.ram_mb == null ? 'Unknown' : `${vm.ram_mb} MB`}</dd></div>
        <div><dt>Configured storage</dt><dd>{vm.disk_gb == null ? 'Unknown' : `${vm.disk_gb} GB`}</dd></div>
        <div><dt>OS field</dt><dd>{vm.os_type || 'Unknown; guest data has not been collected'}</dd></div>
        <div><dt>Network metadata</dt><dd>Not collected by the current provider inventory.</dd></div>
        <div><dt>Capabilities</dt><dd>{vm.capabilities.length ? vm.capabilities.join(', ') : 'None reported'}</dd></div>
      </dl>
      {canManage && <div className="slice-detail-actions"><button className="slice-button" onClick={() => setEditing((value) => !value)}>{editing ? 'Cancel edit' : 'Edit managed metadata'}</button></div>}
      {editing && canManage && <form className="slice-form slice-metadata-form" onSubmit={saveMetadata}>
        <label>Managed label<input maxLength={200} value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} /></label>
        <label>OS field<input maxLength={80} value={form.os_type} onChange={(event) => setForm({ ...form, os_type: event.target.value })} /></label>
        <label>Criticality<select value={form.criticality} onChange={(event) => setForm({ ...form, criticality: event.target.value })}>{['unknown', 'low', 'medium', 'high', 'critical'].map((item) => <option key={item}>{item}</option>)}</select></label>
        <label>Configured vCPU<input type="number" min="1" max="512" value={form.cpu_cores} onChange={(event) => setForm({ ...form, cpu_cores: event.target.value })} /></label>
        <label>Configured RAM (MB)<input type="number" min="1" max="4194304" value={form.ram_mb} onChange={(event) => setForm({ ...form, ram_mb: event.target.value })} /></label>
        <label>Configured storage (GB)<input type="number" min="1" max="1048576" value={form.disk_gb} onChange={(event) => setForm({ ...form, disk_gb: event.target.value })} /></label>
        <button className="slice-primary" disabled={busy}>{busy ? 'Saving…' : 'Save metadata'}</button>
      </form>}
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Asset association</h2><p>Optional, explicit, one-to-one relationship. VM lifecycle remains available without a linked asset.</p></div></div>
      {linkedAsset ? <div className="slice-associated-record"><div><strong>{linkedAsset.name}</strong><small>{linkedAsset.hostname || 'No hostname'} · {linkedAsset.ip_address || 'No IP address'} · {linkedAsset.asset_type} · {linkedAsset.criticality}</small></div><div className="slice-row-actions"><button className="slice-link" onClick={() => navigate(`/assets/${linkedAsset.id}`)}>View asset</button>{canManage && <button className="slice-link danger" onClick={() => setUnlinking(true)}>Unlink asset</button>}</div></div> : <div className="slice-state">No asset is linked. This does not prevent authorized VM operations.</div>}
      {canManage && !vm.asset && <div className="slice-detail-actions"><button className="slice-button" onClick={() => setRegistering(true)}>Create asset</button><button className="slice-button" onClick={() => setLinking(true)}>Link existing asset</button></div>}
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Authorized lifecycle actions</h2><p>Actions are queued as durable jobs; no operation is retried automatically.</p></div></div><LifecycleControls vm={vm} canOperate={canOperate} providerAvailable={provider?.available === true} providerReason={provider?.reason} onQueued={() => load()} /></section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Recent VM jobs</h2><p>Job history is read from PostgreSQL.</p></div>{canReadJobs && <button className="slice-button" onClick={() => navigate('/jobs')}>Open VM Jobs</button>}</div>{!canReadJobs ? <p className="slice-state">Your role cannot view VM job history.</p> : jobs.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Job</th><th>Action</th><th>Status</th><th>Result</th><th>Created</th></tr></thead><tbody>{jobs.map((job) => <tr key={job.id}><td><code>{job.id.slice(0, 8)}</code></td><td>{job.action}</td><td>{job.status}</td><td>{job.human_result}</td><td>{new Date(job.created_at).toLocaleString()}</td></tr>)}</tbody></table></div> : <p className="slice-state">No jobs recorded for this VM.</p>}</section>
    {registering && <AssetRegistrationDialog key={vm.id} vm={vm} onClose={() => setRegistering(false)} onCreated={(assetId) => { setRegistering(false); setNotice('Asset created and linked.'); navigate(`/assets/${assetId}`); }} />}
    {linking && <AssetAssociationDialog key={vm.id} open vm={vm} onClose={() => setLinking(false)} onLink={linkAsset} />}
    <ConfirmDialog open={unlinking} title="Unlink asset" message={`Unlink ${linkedAsset?.name || 'the asset'} from ${name}? Both records will be retained.`} confirmLabel="Unlink asset" busy={busy} onCancel={() => setUnlinking(false)} onConfirm={unlinkAsset} />
  </div>;
}

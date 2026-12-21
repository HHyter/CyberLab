import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { ConfirmDialog } from '../../components/ui/Dialog.jsx';
import VMSelectionDialog from './VMSelectionDialog.jsx';
import LifecycleControls from './LifecycleControls.jsx';
import './inventory.css';

/** @param {{assetId: number, permissions: string[], navigate: (path: string) => void}} props */
export default function AssetDetailsPage({ assetId, permissions, navigate }) {
  const [asset, setAsset] = useState(/** @type {import('../../types').AssetRecord | null} */ (null));
  const [linkedVm, setLinkedVm] = useState(/** @type {import('../../types').VMRecord | null} */ (null));
  const [providerAvailable, setProviderAvailable] = useState(false);
  const [providerReason, setProviderReason] = useState(/** @type {string | null} */ (null));
  const [form, setForm] = useState({ name: '', hostname: '', ip_address: '', asset_type: 'server', criticality: 'unknown', description: '' });
  const [editing, setEditing] = useState(false);
  const [linking, setLinking] = useState(false);
  const [pending, setPending] = useState(/** @type {'archive' | 'unlink' | null} */ (null));
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const canManage = permissions.includes('inventory:manage');
  const canOperate = permissions.includes('vm:operate');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const result = /** @type {import('../../types').AssetRecord} */ (await api(`/api/v1/inventory/assets/${assetId}`, { signal }));
      setAsset(result);
      setForm({ name: result.name, hostname: result.hostname || '', ip_address: result.ip_address || '', asset_type: result.asset_type, criticality: result.criticality, description: result.description || '' });
      if (result.linked_vm_id) {
        const [vmValue, providerValue] = await Promise.all([
          api(`/api/v1/inventory/vms/${result.linked_vm_id}`, { signal }),
          api('/api/v1/hypervisors', { signal }),
        ]);
        const vm = /** @type {import('../../types').VMRecord} */ (vmValue);
        const providerResult = /** @type {{providers: import('../../types').ProviderRecord[]}} */ (providerValue);
        setLinkedVm(vm);
        const provider = providerResult.providers.find((item) => item.provider === vm.provider);
        setProviderAvailable(provider?.available === true);
        setProviderReason(provider?.reason || null);
      } else {
        setLinkedVm(null);
        setProviderAvailable(false);
        setProviderReason(null);
      }
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Asset details could not be loaded.'));
    } finally { if (!signal?.aborted) setLoading(false); }
  }, [assetId]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function save(event) {
    event.preventDefault();
    if (!asset || busy) return;
    setBusy(true); setError(''); setNotice('');
    try {
      await api(`/api/v1/inventory/assets/${asset.id}`, { method: 'PATCH', body: JSON.stringify({
        name: form.name.trim(), hostname: form.hostname.trim() || null, ip_address: form.ip_address.trim() || null,
        asset_type: form.asset_type, criticality: form.criticality, description: form.description.trim() || null,
      }) });
      setEditing(false); setNotice('Asset details saved.'); await load();
    } catch (reason) { setError(errorMessage(reason, 'Asset details could not be saved.')); }
    finally { setBusy(false); }
  }

  /** @param {import('../../types').VMRecord} vm */
  async function linkVm(vm) {
    if (!asset) return;
    await api(`/api/v1/inventory/vms/${vm.id}/asset/${asset.id}`, { method: 'POST', body: '{}' });
    setLinking(false); setNotice('The VM and asset are linked.'); await load();
  }

  async function confirmPending() {
    if (!asset || !pending || busy) return;
    setBusy(true); setError('');
    try {
      if (pending === 'archive') {
        await api(`/api/v1/inventory/assets/${asset.id}`, { method: 'DELETE' });
        navigate('/assets');
      } else if (linkedVm) {
        await api(`/api/v1/inventory/vms/${linkedVm.id}/asset`, { method: 'DELETE' });
        setPending(null); setNotice('The asset and VM are unlinked; both records remain.'); await load();
      }
    } catch (reason) { setError(errorMessage(reason, 'The requested asset action failed.')); }
    finally { setBusy(false); }
  }

  if (loading && !asset) return <div className="slice-state" role="status">Loading asset details…</div>;
  if (!asset) return <div className="slice-page"><div className="slice-alert" role="alert">{error || 'Asset details are unavailable.'}</div><button className="slice-button" onClick={() => load()}>Retry</button></div>;

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">MANAGED INVENTORY · ASSET #{asset.id}</p><h1>{asset.name}</h1><p className="slice-muted">{asset.registration_source === 'virtual_machine' ? 'Registered from a discovered VM; absent guest identity remains unknown.' : 'Manually registered asset.'}</p></div><button className="slice-button" onClick={() => load()} disabled={loading}>Refresh details</button></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}{notice && <div className="slice-success" role="status">{notice}</div>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>General information</h2><p>Record timestamps are stored in PostgreSQL.</p></div><span className="slice-role-tag">{asset.criticality} criticality</span></div>
      <dl className="slice-definition"><div><dt>Name</dt><dd>{asset.name}</dd></div><div><dt>Hostname</dt><dd>{asset.hostname || 'Unknown'}</dd></div><div><dt>IP address</dt><dd>{asset.ip_address || 'Unknown'}</dd></div><div><dt>Asset type</dt><dd>{asset.asset_type}</dd></div><div><dt>Criticality</dt><dd>{asset.criticality}</dd></div><div><dt>Group</dt><dd>{asset.group?.name || 'No group'}</dd></div><div><dt>Tags</dt><dd>{asset.tags.length ? asset.tags.map((tag) => tag.name).join(', ') : 'No tags'}</dd></div><div><dt>Description</dt><dd>{asset.description || 'No description'}</dd></div><div><dt>Created</dt><dd>{new Date(asset.created_at).toLocaleString()}</dd></div><div><dt>Updated</dt><dd>{new Date(asset.updated_at).toLocaleString()}</dd></div></dl>
      {canManage && <div className="slice-detail-actions"><button className="slice-button" onClick={() => setEditing((value) => !value)}>{editing ? 'Cancel edit' : 'Edit asset'}</button><button className="slice-button danger-outline" onClick={() => setPending('archive')}>Archive asset</button></div>}
      {editing && canManage && <form className="slice-form slice-metadata-form" onSubmit={save}><label>Name<input required minLength={1} maxLength={160} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label><label>Hostname<input maxLength={253} value={form.hostname} onChange={(event) => setForm({ ...form, hostname: event.target.value })} /></label><label>IP address<input maxLength={45} value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} /></label><label>Type<select value={form.asset_type} onChange={(event) => setForm({ ...form, asset_type: event.target.value })}>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((item) => <option key={item}>{item}</option>)}</select></label><label>Criticality<select value={form.criticality} onChange={(event) => setForm({ ...form, criticality: event.target.value })}>{['unknown', 'low', 'medium', 'high', 'critical'].map((item) => <option key={item}>{item}</option>)}</select></label><label>Description<textarea rows={3} maxLength={4000} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></label><button className="slice-primary" disabled={busy}>{busy ? 'Saving…' : 'Save asset'}</button></form>}
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Virtual infrastructure</h2><p>Asset association is explicit. Guest details are not inferred from hypervisor names.</p></div></div>
      {linkedVm ? <><dl className="slice-definition"><div><dt>VM</dt><dd>{linkedVm.display_name || linkedVm.name}</dd></div><div><dt>Provider</dt><dd>{linkedVm.provider} · {providerAvailable ? 'available' : providerReason || 'unavailable'}</dd></div><div><dt>Provider identifier</dt><dd><code>{linkedVm.identifier}</code></dd></div><div><dt>Observed state</dt><dd>{linkedVm.observed_status}{linkedVm.stale ? ' · stale' : ''}</dd></div><div><dt>Observation</dt><dd>{linkedVm.observed_at ? new Date(linkedVm.observed_at).toLocaleString() : 'Never observed'}</dd></div><div><dt>Configured resources</dt><dd>{linkedVm.cpu_cores ?? 'Unknown'} vCPU · {linkedVm.ram_mb == null ? 'Unknown' : `${linkedVm.ram_mb} MB RAM`} · {linkedVm.disk_gb == null ? 'Unknown' : `${linkedVm.disk_gb} GB storage`}</dd></div></dl><div className="slice-detail-actions"><button className="slice-link" onClick={() => navigate(`/vms/${linkedVm.id}`)}>View virtual machine</button>{canManage && <button className="slice-link danger" onClick={() => setPending('unlink')}>Unlink VM</button>}</div><h3>Authorized VM lifecycle actions</h3><LifecycleControls vm={linkedVm} canOperate={canOperate} providerAvailable={providerAvailable} providerReason={providerReason} onQueued={() => load()} /></> : <><p className="slice-state">No VM is linked to this asset. This is valid for physical and network assets.</p>{canManage && <button className="slice-button" onClick={() => setLinking(true)}>Link virtual machine</button>}</>}
    </section>
    <VMSelectionDialog open={linking} asset={asset} onClose={() => setLinking(false)} onLink={linkVm} />
    <ConfirmDialog open={pending === 'archive'} title="Archive asset" message={`Archive ${asset.name}? The asset record and its audit history are retained.`} confirmLabel="Archive asset" busy={busy} onCancel={() => setPending(null)} onConfirm={confirmPending} />
    <ConfirmDialog open={pending === 'unlink'} title="Unlink virtual machine" message={`Unlink ${linkedVm?.display_name || linkedVm?.name || 'the VM'} from ${asset.name}? Both records are retained.`} confirmLabel="Unlink VM" busy={busy} onCancel={() => setPending(null)} onConfirm={confirmPending} />
  </div>;
}

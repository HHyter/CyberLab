import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight } from '../../utils/actions.js';
import './inventory.css';
/** @typedef {import('../../types').AssetForm} AssetForm */
/** @typedef {import('../../types').AssetRecord} AssetRecord */
/** @typedef {import('../../types').VMRecord} VMRecord */

/** @type {AssetForm} */
const EMPTY_FORM = { name: '', hostname: '', ip_address: '', asset_type: 'server', criticality: 'unknown', description: '' };

/** @param {{permissions: string[]}} props */
export default function AssetsPage({ permissions }) {
  const [assets, setAssets] = useState(/** @type {AssetRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [vms, setVms] = useState(/** @type {VMRecord[]} */ ([]));
  const [form, setForm] = useState(/** @type {AssetForm} */ (EMPTY_FORM));
  const [editingId, setEditingId] = useState(/** @type {number | null} */ (null));
  const [selectedVms, setSelectedVms] = useState(/** @type {Record<number, string>} */ ({}));
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [assetType, setAssetType] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const inFlightRef = useRef(new Set());
  const canManage = permissions.includes('inventory:manage');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    const query = new URLSearchParams({ page: String(page), page_size: '25' });
    if (search) query.set('search', search);
    if (assetType) query.set('asset_type', assetType);
    try {
      const [assetResult, vmResult] = await Promise.all([
        api(`/api/v1/inventory/assets?${query}`, { signal }),
        api('/api/v1/inventory/vms?page=1&page_size=100', { signal }),
      ]);
      setAssets(assetResult.items);
      setTotal(assetResult.total);
      setVms(vmResult.items);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Could not load assets.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [assetType, page, search]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  function resetForm() {
    setForm(EMPTY_FORM);
    setEditingId(null);
  }

  /** @param {AssetRecord} asset */
  function beginEdit(asset) {
    setForm({
      name: asset.name,
      hostname: asset.hostname || '',
      ip_address: asset.ip_address || '',
      asset_type: asset.asset_type,
      criticality: asset.criticality,
      description: asset.description || '',
    });
    setEditingId(asset.id);
    setNotice('');
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submit(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'asset-save', async () => {
    setBusy('save');
    setError('');
    setNotice('');
    const body = {
      name: form.name.trim(),
      hostname: form.hostname.trim() || null,
      ip_address: form.ip_address.trim() || null,
      asset_type: form.asset_type,
      criticality: form.criticality,
      description: form.description.trim() || null,
    };
    try {
      await api(editingId ? `/api/v1/inventory/assets/${editingId}` : '/api/v1/inventory/assets', {
        method: editingId ? 'PATCH' : 'POST',
        body: JSON.stringify(body),
      });
      setNotice(editingId ? 'Asset updated.' : 'Asset created.');
      resetForm();
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The asset could not be saved.'));
    } finally {
      setBusy('');
    }
    });
  }

  /** @param {AssetRecord} asset */
  async function archive(asset) {
    await runSingleFlight(inFlightRef.current, `archive:${asset.id}`, async () => {
      await confirmThenRun(`Archive ${asset.name}? The record and its audit history will be retained.`, async () => {
        setBusy(`archive:${asset.id}`);
        setError('');
        setNotice('');
        try {
          await api(`/api/v1/inventory/assets/${asset.id}`, { method: 'DELETE' });
          setNotice('Asset archived and retained.');
          await load();
        } catch (reason) {
          setError(errorMessage(reason, 'The asset could not be archived.'));
        } finally {
          setBusy('');
        }
      });
    });
  }

  /** @param {AssetRecord} asset */
  async function changeLink(asset) {
    await runSingleFlight(inFlightRef.current, `link:${asset.id}`, async () => {
      const change = async () => {
        setBusy(`link:${asset.id}`);
        setError('');
        setNotice('');
        try {
          if (asset.linked_vm_id) {
            await api(`/api/v1/inventory/vms/${asset.linked_vm_id}/asset`, { method: 'DELETE' });
            setNotice('VM and asset were unlinked; both records remain.');
          } else {
            const vmId = Number(selectedVms[asset.id]);
            if (!vmId) throw new Error('Choose a VM before linking this asset.');
            await api(`/api/v1/inventory/vms/${vmId}/asset/${asset.id}`, { method: 'POST', body: '{}' });
            setNotice('VM and asset linked.');
          }
          await load();
        } catch (reason) {
          setError(errorMessage(reason, 'The VM and asset could not be linked.'));
        } finally {
          setBusy('');
        }
      };
      if (asset.linked_vm_id) {
        await confirmThenRun('Unlink this VM and asset? Both records will be retained.', change);
      } else {
        await change();
      }
    });
  }

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">MANAGED INVENTORY</p><h1>Assets</h1><p className="slice-muted">Create and maintain asset records. VM links are explicit and one-to-one; hostnames are never matched automatically.</p></div><span className="slice-count">{total} active assets</span></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      {canManage && <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>{editingId ? 'Edit asset' : 'Register asset'}</h2><p>At least one hostname or IP address is required. IPv4 and IPv6 are accepted.</p></div>{editingId && <button className="slice-button" type="button" onClick={resetForm}>Cancel</button>}</div>
        <form className="slice-form" onSubmit={submit}>
          <label>Name<input required minLength={1} maxLength={160} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
          <label>Hostname<input maxLength={253} value={form.hostname} onChange={(event) => setForm({ ...form, hostname: event.target.value })} placeholder="host.lab.local" /></label>
          <label>IP address<input value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="IPv4 or IPv6" /></label>
          <label>Type<select value={form.asset_type} onChange={(event) => setForm({ ...form, asset_type: /** @type {import('../../types').AssetType} */ (event.target.value) })}>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((value) => <option key={value}>{value}</option>)}</select></label>
          <label>Criticality<select value={form.criticality} onChange={(event) => setForm({ ...form, criticality: /** @type {import('../../types').Criticality} */ (event.target.value) })}>{['unknown', 'low', 'medium', 'high', 'critical'].map((value) => <option key={value}>{value}</option>)}</select></label>
          <label>Description<input maxLength={4000} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></label>
          <button className="slice-primary" disabled={busy === 'save'}>{busy === 'save' ? 'Saving…' : editingId ? 'Save changes' : 'Create asset'}</button>
        </form>
      </section>}
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>Asset register</h2><p>Archived records are retained and excluded from this active list.</p></div><button className="slice-button" onClick={() => load()} disabled={loading}>Refresh</button></div>
        <form className="slice-toolbar" onSubmit={(event) => { event.preventDefault(); setPage(1); setSearch(searchInput.trim()); }}>
          <label className="slice-filter">Search assets<input value={searchInput} maxLength={128} onChange={(event) => setSearchInput(event.target.value)} placeholder="Name or hostname" /></label>
          <label className="slice-filter">Type<select value={assetType} onChange={(event) => { setPage(1); setAssetType(event.target.value); }}><option value="">All types</option>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((value) => <option key={value}>{value}</option>)}</select></label>
          <button className="slice-button" type="submit">Apply filters</button>
        </form>
        {loading && !assets.length ? <div className="slice-state" role="status">Loading assets…</div> : assets.length === 0 ? <div className="slice-state">No persisted assets found.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Name</th><th>Hostname / address</th><th>Type</th><th>Criticality</th><th>VM association</th><th>Actions</th></tr></thead><tbody>{assets.map((asset) => (
          <tr key={asset.id}>
            <td><strong>{asset.name}</strong>{asset.description && <small className="slice-subline">{asset.description}</small>}</td>
            <td>{asset.hostname || '—'}<small className="slice-subline">{asset.ip_address || 'No IP address'}</small></td>
            <td>{asset.asset_type}</td><td>{asset.criticality}</td>
            <td>{asset.linked_vm_id ? <span>VM #{asset.linked_vm_id}</span> : canManage ? <label className="slice-inline-select"><span className="slice-sr-only">Choose VM for {asset.name}</span><select value={selectedVms[asset.id] || ''} onChange={(event) => setSelectedVms({ ...selectedVms, [asset.id]: event.target.value })}><option value="">Choose VM</option>{vms.filter((vm) => !vm.asset || vm.asset.id === asset.id).map((vm) => <option key={vm.id} value={vm.id}>{vm.display_name || vm.name} · {vm.provider}</option>)}</select></label> : 'Unlinked'}</td>
            <td>{canManage ? <div className="slice-row-actions"><button className="slice-link" onClick={() => beginEdit(asset)}>Edit</button><button className="slice-link" disabled={busy === `link:${asset.id}`} onClick={() => changeLink(asset)}>{asset.linked_vm_id ? 'Unlink' : 'Link'}</button><button className="slice-link danger" disabled={busy === `archive:${asset.id}`} onClick={() => archive(asset)}>Archive</button></div> : <span className="slice-muted">Read only</span>}</td>
          </tr>
        ))}</tbody></table></div>}
        <div className="slice-pagination"><span>{total} records</span><div><button className="slice-button" disabled={page <= 1 || loading} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {Math.max(1, Math.ceil(total / 25))}</span><button className="slice-button" disabled={page >= Math.max(1, Math.ceil(total / 25)) || loading} onClick={() => setPage((current) => Math.min(Math.max(1, Math.ceil(total / 25)), current + 1))}>Next</button></div></div>
      </section>
    </div>
  );
}

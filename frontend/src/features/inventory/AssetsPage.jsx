import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight } from '../../utils/actions.js';
import { Dialog } from '../../components/ui/Dialog.jsx';
import AssetRegistrationDialog from './AssetRegistrationDialog.jsx';
import AssetTaxonomyManager from './AssetTaxonomyManager.jsx';
import VMSelectionDialog from './VMSelectionDialog.jsx';
import './inventory.css';
/** @typedef {import('../../types').AssetForm} AssetForm */
/** @typedef {import('../../types').AssetRecord} AssetRecord */
/** @typedef {import('../../types').VMRecord} VMRecord */

/** @type {AssetForm} */
const EMPTY_FORM = { name: '', hostname: '', ip_address: '', asset_type: 'server', criticality: 'unknown', description: '', group_id: null, tag_ids: [] };

/** @param {{permissions: string[], navigate: (path: string) => void}} props */
export default function AssetsPage({ permissions, navigate }) {
  const [assets, setAssets] = useState(/** @type {AssetRecord[]} */ ([]));
  const [groups, setGroups] = useState(/** @type {import('../../types').AssetGroupRecord[]} */ ([]));
  const [tags, setTags] = useState(/** @type {import('../../types').AssetTagRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [vms, setVms] = useState(/** @type {VMRecord[]} */ ([]));
  const [form, setForm] = useState(/** @type {AssetForm} */ (EMPTY_FORM));
  const [editingId, setEditingId] = useState(/** @type {number | null} */ (null));
  const [registerFromVmOpen, setRegisterFromVmOpen] = useState(false);
  const [chosenVmId, setChosenVmId] = useState(/** @type {number | null} */ (null));
  const [registrationVm, setRegistrationVm] = useState(/** @type {VMRecord | null} */ (null));
  const [assetToLink, setAssetToLink] = useState(/** @type {AssetRecord | null} */ (null));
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
      const [assetResult, vmResult, groupResult, tagResult] = await Promise.all([
        api(`/api/v1/inventory/assets?${query}`, { signal }),
        api('/api/v1/inventory/vms?page=1&page_size=100&unlinked_only=true', { signal }),
        api('/api/v1/inventory/asset-groups', { signal }),
        api('/api/v1/inventory/asset-tags', { signal }),
      ]);
      setAssets(assetResult.items);
      setTotal(assetResult.total);
      setVms(vmResult.items);
      setGroups(groupResult);
      setTags(tagResult);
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
      group_id: asset.group_id,
      tag_ids: asset.tags.map((tag) => tag.id),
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
      group_id: form.group_id,
      tag_ids: form.tag_ids,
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

  /** @param {import('../../types').VMRecord} vm */
  async function linkAssetToVm(vm) {
    if (!assetToLink) return;
    await runSingleFlight(inFlightRef.current, `link:${assetToLink.id}`, async () => {
      setBusy(`link:${assetToLink.id}`);
      setError('');
      try {
        await api(`/api/v1/inventory/vms/${vm.id}/asset/${assetToLink.id}`, { method: 'POST', body: '{}' });
        setNotice('VM and asset linked.');
        setAssetToLink(null);
        await load();
      } catch (reason) {
        setError(errorMessage(reason, 'The VM and asset could not be linked.'));
        throw reason;
      } finally { setBusy(''); }
    });
  }

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">MANAGED INVENTORY</p><h1>Assets</h1><p className="slice-muted">Create and maintain asset records. VM links are explicit and one-to-one; hostnames are never matched automatically.</p></div><div className="slice-heading-actions"><span className="slice-count">{total} active assets</span>{canManage && <button className="slice-button" onClick={() => { setChosenVmId(null); setRegisterFromVmOpen(true); }}>Register from VM</button>}</div></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      {canManage && <AssetTaxonomyManager groups={groups} tags={tags} onChanged={() => load()} />}
      {canManage && <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>{editingId ? 'Edit asset' : 'Register asset'}</h2><p>At least one hostname or IP address is required. IPv4 and IPv6 are accepted.</p></div>{editingId && <button className="slice-button" type="button" onClick={resetForm}>Cancel</button>}</div>
        <form className="slice-form" onSubmit={submit}>
          <label>Name<input required minLength={1} maxLength={160} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
          <label>Hostname<input maxLength={253} value={form.hostname} onChange={(event) => setForm({ ...form, hostname: event.target.value })} placeholder="host.lab.local" /></label>
          <label>IP address<input value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="IPv4 or IPv6" /></label>
          <label>Type<select value={form.asset_type} onChange={(event) => setForm({ ...form, asset_type: /** @type {import('../../types').AssetType} */ (event.target.value) })}>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((value) => <option key={value}>{value}</option>)}</select></label>
          <label>Criticality<select value={form.criticality} onChange={(event) => setForm({ ...form, criticality: /** @type {import('../../types').Criticality} */ (event.target.value) })}>{['unknown', 'low', 'medium', 'high', 'critical'].map((value) => <option key={value}>{value}</option>)}</select></label>
          <label>Description<input maxLength={4000} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></label>
          <label>Group<select value={form.group_id == null ? '' : String(form.group_id)} onChange={(event) => setForm({ ...form, group_id: event.target.value ? Number(event.target.value) : null })}><option value="">No group</option>{groups.map((group) => <option key={group.id} value={String(group.id)}>{group.name}</option>)}</select></label>
          <label>Tags<select multiple size={Math.min(5, Math.max(2, tags.length))} value={form.tag_ids.map(String)} onChange={(event) => setForm({ ...form, tag_ids: Array.from(event.currentTarget.selectedOptions, (option) => Number(option.value)) })}>{tags.map((tag) => <option key={tag.id} value={String(tag.id)}>{tag.name}</option>)}</select></label>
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
        {loading && !assets.length ? <div className="slice-state" role="status">Loading assets…</div> : assets.length === 0 ? <div className="slice-state">No persisted assets found.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Name</th><th>Hostname / address</th><th>Type</th><th>Criticality</th><th>Group / tags</th><th>VM association</th><th>Actions</th></tr></thead><tbody>{assets.map((asset) => { const linkedVm = asset.linked_vm; return (
          <tr key={asset.id}>
            <td><strong>{asset.name}</strong>{asset.description && <small className="slice-subline">{asset.description}</small>}</td>
            <td>{asset.hostname || '—'}<small className="slice-subline">{asset.ip_address || 'No IP address'}</small></td>
            <td>{asset.asset_type}</td><td>{asset.criticality}</td><td>{asset.group?.name || 'No group'}<small className="slice-subline">{asset.tags.length ? asset.tags.map((tag) => tag.name).join(', ') : 'No tags'}</small></td>
            <td>{linkedVm ? <><button className="slice-link" onClick={() => navigate(`/vms/${linkedVm.id}`)}>{linkedVm.display_name || linkedVm.name}</button><small className="slice-subline">{linkedVm.provider} · {linkedVm.observed_status}{linkedVm.stale ? ' · stale' : ''}</small><small className="slice-subline">Observed {linkedVm.observed_at ? new Date(linkedVm.observed_at).toLocaleString() : 'never'}</small></> : 'Unlinked'}</td>
            <td><div className="slice-row-actions"><button className="slice-link" onClick={() => navigate(`/assets/${asset.id}`)}>Details</button>{canManage && <><button className="slice-link" onClick={() => beginEdit(asset)}>Edit</button>{!asset.linked_vm_id && <button className="slice-link" onClick={() => setAssetToLink(asset)}>Link VM</button>}<button className="slice-link danger" disabled={busy === `archive:${asset.id}`} onClick={() => archive(asset)}>Archive</button></>}</div></td>
          </tr>
        );})}</tbody></table></div>}
        <div className="slice-pagination"><span>{total} records</span><div><button className="slice-button" disabled={page <= 1 || loading} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {Math.max(1, Math.ceil(total / 25))}</span><button className="slice-button" disabled={page >= Math.max(1, Math.ceil(total / 25)) || loading} onClick={() => setPage((current) => Math.min(Math.max(1, Math.ceil(total / 25)), current + 1))}>Next</button></div></div>
      </section>
      <Dialog open={registerFromVmOpen} title="Register asset from VM" description="Choose a persisted, unlinked provider observation. No VM will be powered on." onClose={() => setRegisterFromVmOpen(false)}>
        {vms.length ? <div className="slice-choice-list" role="radiogroup" aria-label="Unlinked VMs available for asset registration">{vms.filter((vm) => !vm.asset).map((vm) => <label key={vm.id} className={`slice-choice ${chosenVmId === vm.id ? 'is-selected' : ''}`}><input type="radio" name="register-vm" checked={chosenVmId === vm.id} onChange={() => setChosenVmId(vm.id)} /><span><strong>{vm.display_name || vm.name}</strong><small>{vm.provider} · {vm.observed_status}{vm.stale ? ' · stale' : ''} · {vm.identifier}</small></span></label>)}</div> : <p className="slice-state">No unlinked VM observations are available. Refresh the provider inventory first.</p>}
        <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={() => setRegisterFromVmOpen(false)}>Cancel</button><button type="button" className="slice-primary" disabled={!chosenVmId} onClick={() => { const selected = vms.find((vm) => vm.id === chosenVmId); if (selected) { setRegistrationVm(selected); setRegisterFromVmOpen(false); } }}>Continue</button></div>
      </Dialog>
      {registrationVm && <AssetRegistrationDialog key={registrationVm.id} vm={registrationVm} onClose={() => setRegistrationVm(null)} onCreated={(assetId) => { setRegistrationVm(null); setNotice('Asset created and linked.'); navigate(`/assets/${assetId}`); }} />}
      {assetToLink && <VMSelectionDialog open asset={assetToLink} onClose={() => setAssetToLink(null)} onLink={linkAssetToVm} />}
    </div>
  );
}

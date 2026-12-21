import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight, vmObservedStateExplanation } from '../../utils/actions.js';
import { ConfirmDialog } from '../../components/ui/Dialog.jsx';
import AssetRegistrationDialog from './AssetRegistrationDialog.jsx';
import AssetAssociationDialog from './AssetAssociationDialog.jsx';
import LifecycleControls from './LifecycleControls.jsx';
import './inventory.css';
/** @typedef {import('../../types').VMAction} VMAction */
/** @typedef {import('../../types').VMRecord} VMRecord */
/** @typedef {import('../../types').ProviderRecord} ProviderRecord */

/** @type {import('../../types').VMStatus[]} */
const STATES = ['running', 'stopped', 'paused', 'suspended', 'transitioning', 'unknown', 'unavailable'];
/** @param {unknown} reason */
function errorText(reason) {
  return errorMessage(reason, 'The inventory request failed.');
}

/** @param {{permissions: string[], navigate: (path: string) => void}} props */
export default function VMsPage({ permissions, navigate }) {
  const [items, setItems] = useState(/** @type {VMRecord[]} */ ([]));
  const [providers, setProviders] = useState(/** @type {ProviderRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [state, setState] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [registrationVm, setRegistrationVm] = useState(/** @type {VMRecord | null} */ (null));
  const [linkingVm, setLinkingVm] = useState(/** @type {VMRecord | null} */ (null));
  const [unregisteringVm, setUnregisteringVm] = useState(/** @type {VMRecord | null} */ (null));
  const inFlightRef = useRef(new Set());

  const canManage = permissions.includes('inventory:manage');
  const canSync = permissions.includes('inventory:sync');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    const query = new URLSearchParams({ page: String(page), page_size: '25', sort: 'last_seen', order: 'desc' });
    if (search) query.set('search', search);
    if (state) query.set('state', state);
    try {
      const [result, providerResult] = await Promise.all([
        api(`/api/v1/inventory/vms?${query}`, { signal }),
        api('/api/v1/hypervisors', { signal }),
      ]);
      setItems(result.items);
      setTotal(result.total);
      setProviders(providerResult.providers);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) {
        setProviders([]);
        setError(errorText(reason));
      }
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [page, search, state]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  async function refresh() {
    await runSingleFlight(inFlightRef.current, 'inventory-sync', async () => {
    setError('');
    setNotice('Refreshing from configured hypervisor adapters…');
    setBusy('sync');
    try {
      const result = /** @type {{providers: ProviderRecord[]}} */ (await api('/api/v1/inventory/sync', { method: 'POST', body: '{}' }));
      const unavailable = result.providers.filter((provider) => !provider.available).length;
      setNotice(unavailable ? `Refresh completed with ${unavailable} unavailable provider(s). Existing observations were retained.` : 'Inventory refresh completed.');
      await load();
    } catch (reason) {
      setNotice('');
      setError(errorText(reason));
    } finally {
      setBusy('');
    }
    });
  }

  /** @param {VMRecord} vm @param {string} value */
  async function saveDisplayName(vm, value) {
    await runSingleFlight(inFlightRef.current, `vm-metadata:${vm.id}`, async () => {
    setBusy(`metadata:${vm.id}`);
    setError('');
    setNotice('');
    try {
      await api(`/api/v1/inventory/vms/${vm.id}/metadata`, {
        method: 'PATCH',
        body: JSON.stringify({ display_name: value.trim() || null }),
      });
      setNotice('VM metadata updated.');
      await load();
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      setBusy('');
    }
    });
  }

  /** @param {VMRecord} vm */
  async function unlinkAsset(vm) {
    await runSingleFlight(inFlightRef.current, `vm-unlink:${vm.id}`, async () => {
    await confirmThenRun(`Unlink the asset from ${vm.display_name || vm.name}? Both records will be retained.`, async () => {
    setBusy(`unlink:${vm.id}`);
    setError('');
    setNotice('');
    try {
      await api(`/api/v1/inventory/vms/${vm.id}/asset`, { method: 'DELETE' });
      setNotice('VM and asset were unlinked; both records remain.');
      await load();
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      setBusy('');
    }
    });
    });
  }

  async function confirmUnregister() {
    const vm = unregisteringVm;
    if (!vm) return;
    await runSingleFlight(inFlightRef.current, `vm-unregister:${vm.id}`, async () => {
      setBusy(`unregister:${vm.id}`);
      setError('');
      setNotice('');
      try {
        await api(`/api/v1/inventory/vms/${vm.id}`, { method: 'DELETE' });
        setUnregisteringVm(null);
        setNotice(`${vm.display_name || vm.name} was removed from CyberLab. The provider VM and its records were retained.`);
        await load();
      } catch (reason) {
        setError(errorText(reason));
      } finally {
        setBusy('');
      }
    });
  }

  /** @param {import('../../types').AssetRecord} asset */
  async function linkAsset(asset) {
    if (!linkingVm) return;
    await api(`/api/v1/inventory/vms/${linkingVm.id}/asset/${asset.id}`, { method: 'POST', body: '{}' });
    setLinkingVm(null);
    setNotice('VM and asset linked.');
    await load();
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  function applyFilters(event) {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput.trim());
  }

  const pageCount = Math.max(1, Math.ceil(total / 25));

  return (
    <div className="slice-page">
      <header className="slice-page-heading">
        <div>
          <p className="slice-eyebrow">VIRTUALIZATION</p>
          <h1>Virtual machines</h1>
          <p className="slice-muted">Persisted provider observations. A stale or unknown state is shown as recorded; unavailable data is not interpreted as stopped.</p>
        </div>
        {canSync && <button className="slice-button" onClick={refresh} disabled={busy === 'sync'}>{busy === 'sync' ? 'Refreshing…' : 'Refresh providers'}</button>}
      </header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      <section className="slice-provider-grid" aria-label="Hypervisor adapter status">{providers.map((provider) => <article className="slice-provider-card" key={provider.provider}><span className={`slice-status ${provider.available ? 'is-active' : 'is-disabled'}`}>{provider.available ? 'Available' : 'Unavailable'}</span><strong>{provider.provider}</strong><small>{provider.version || provider.reason || 'No version reported'}</small><small>{provider.capabilities.length ? provider.capabilities.join(', ') : 'No capabilities reported'}</small></article>)}</section>
      <section className="slice-panel">
        <form className="slice-toolbar" onSubmit={applyFilters}>
          <label className="slice-filter">Search VMs<input value={searchInput} maxLength={128} onChange={(event) => setSearchInput(event.target.value)} placeholder="Name or provider inventory label" /></label>
          <label className="slice-filter">Observed state<select value={state} onChange={(event) => { setPage(1); setState(event.target.value); }}><option value="">All states</option>{STATES.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
          <button className="slice-button" type="submit">Apply filters</button>
        </form>
        {loading && !items.length ? <div className="slice-state" role="status">Loading VM inventory…</div> : items.length === 0 ? <div className="slice-state">No persisted VM observations match these filters.</div> : (
          <div className="slice-table-wrap">
            <table className="slice-table">
              <thead><tr><th>Name</th><th>Provider</th><th>Observed state</th><th>Freshness</th><th>Linked asset</th><th>Actions</th></tr></thead>
              <tbody>{items.map((vm) => {
                const name = vm.display_name || vm.name;
                const linkedAsset = vm.asset;
                const providerRecord = providers.find((item) => item.provider === vm.provider);
                const providerAvailable = providerRecord?.available === true;
                return <tr key={vm.id}>
                  <td><button className="slice-link vm-name-link" onClick={() => navigate(`/vms/${vm.id}`)}><strong>{name}</strong></button><small className="slice-subline">{vm.name !== name ? vm.name : vm.identifier}</small>{canManage && <DisplayNameEditor key={`${vm.id}:${vm.display_name || ''}`} vm={vm} busy={busy === `metadata:${vm.id}`} onSave={saveDisplayName} />}</td>
                  <td><span className="slice-role-tag">{vm.provider}</span></td>
                  <td><span className={`slice-status ${vm.observed_status === 'running' ? 'is-active' : 'is-disabled'}`}>{vm.observed_status}</span><small className="slice-subline" title={vm.raw_state || undefined}>{vmObservedStateExplanation(vm)}</small></td>
                  <td>{vm.observed_at ? new Date(vm.observed_at).toLocaleString() : 'Never observed'}</td>
                  <td>{linkedAsset ? <button className="slice-link" onClick={() => navigate(`/assets/${linkedAsset.id}`)}>{linkedAsset.name}</button> : <span>Unlinked</span>}</td>
                  <td><div className="slice-row-actions slice-vm-row-actions"><button className="slice-link" onClick={() => navigate(`/vms/${vm.id}`)}>Details</button>{canManage && !vm.asset && <><button className="slice-link" onClick={() => setRegistrationVm(vm)}>Create asset</button><button className="slice-link" onClick={() => setLinkingVm(vm)}>Link asset</button></>}{canManage && vm.asset && <button className="slice-link danger" disabled={busy === `unlink:${vm.id}`} onClick={() => unlinkAsset(vm)}>Unlink asset</button>}{canManage && <button className="slice-link danger" disabled={busy === `unregister:${vm.id}`} onClick={() => setUnregisteringVm(vm)}>Unregister</button>}<LifecycleControls compact vm={vm} canOperate={permissions.includes('vm:operate')} providerAvailable={providerAvailable} providerReason={providerRecord?.reason} onQueued={() => load()} /></div></td>
                </tr>;
              })}</tbody>
            </table>
          </div>
        )}
        <div className="slice-pagination"><span>{total} VM records</span><div><button className="slice-button" disabled={page <= 1 || loading} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {pageCount}</span><button className="slice-button" disabled={page >= pageCount || loading} onClick={() => setPage((current) => Math.min(pageCount, current + 1))}>Next</button></div></div>
      </section>
      {registrationVm && <AssetRegistrationDialog key={registrationVm.id} vm={registrationVm} onClose={() => setRegistrationVm(null)} onCreated={(assetId) => { setRegistrationVm(null); setNotice('Asset created and linked.'); load(); navigate(`/assets/${assetId}`); }} />}
      {linkingVm && <AssetAssociationDialog open vm={linkingVm} onClose={() => setLinkingVm(null)} onLink={linkAsset} />}
      <ConfirmDialog open={Boolean(unregisteringVm)} title="Unregister VM from CyberLab" message={unregisteringVm ? `Remove ${unregisteringVm.display_name || unregisteringVm.name} from the active CyberLab inventory? This archives only the CyberLab record. It does not power off, delete, or modify the provider VM. Existing links and audit history are retained. A queued, running, or uncertain lifecycle job must be reconciled first.` : ''} confirmLabel="Unregister VM" busy={Boolean(unregisteringVm && busy === `unregister:${unregisteringVm.id}`)} onCancel={() => setUnregisteringVm(null)} onConfirm={confirmUnregister} />
    </div>
  );
}

/** @param {{vm: VMRecord, busy: boolean, onSave: (vm: VMRecord, value: string) => Promise<void>}} props */
function DisplayNameEditor({ vm, busy, onSave }) {
  const [value, setValue] = useState(vm.display_name || '');
  return <form className="slice-display-edit" onSubmit={(event) => { event.preventDefault(); onSave(vm, value); }}>
    <label className="slice-sr-only" htmlFor={`vm-display-${vm.id}`}>Managed display name</label>
    <input id={`vm-display-${vm.id}`} value={value} maxLength={200} onChange={(event) => setValue(event.target.value)} placeholder="Add managed label" />
    <button className="slice-link" disabled={busy || value === (vm.display_name || '')}>Save label</button>
  </form>;
}

import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { runSingleFlight } from '../../utils/actions.js';
import { Dialog } from '../../components/ui/Dialog.jsx';

/** @param {{open: boolean, vm: import('../../types').VMRecord | null, onClose: () => void, onLink: (asset: import('../../types').AssetRecord) => Promise<void>}} props */
export default function AssetAssociationDialog({ open, vm, onClose, onLink }) {
  const [assets, setAssets] = useState(/** @type {import('../../types').AssetRecord[]} */ ([]));
  const [query, setQuery] = useState('');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState(/** @type {number | null} */ (null));
  const [confirming, setConfirming] = useState(false);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const locksRef = useRef(new Set());
  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    if (!open) return;
    setLoading(true);
    const params = new URLSearchParams({ page: '1', page_size: '100' });
    if (search) params.set('search', search);
    try {
      const result = /** @type {{items: import('../../types').AssetRecord[]}} */ (await api(`/api/v1/inventory/assets?${params}`, { signal }));
      setAssets(result.items.filter((asset) => !asset.archived_at && !asset.linked_vm_id));
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Eligible assets could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [open, search]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const selectedVm = vm;
  if (!selectedVm) return null;
  const selectedVmId = selectedVm.id;
  const selected = assets.find((asset) => asset.id === selectedId) || null;

  async function confirmLink() {
    if (!selected) return;
      await runSingleFlight(locksRef.current, `link:${selectedVmId}:${selected.id}`, async () => {
      setBusy(true);
      setError('');
      try { await onLink(selected); }
      catch (reason) { setError(errorMessage(reason, 'The asset could not be linked.')); }
      finally { setBusy(false); }
    });
  }

  return <Dialog open={open} title="Link existing asset" description={`Choose an active unlinked asset for ${selectedVm.display_name || selectedVm.name}. Names and addresses are not matched automatically.`} closeDisabled={busy} onClose={onClose}>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {!confirming ? <>
      <form className="slice-toolbar" onSubmit={(event) => { event.preventDefault(); setSearch(query.trim()); setSelectedId(null); }}>
        <label className="slice-filter">Search by name, hostname or IP<input value={query} maxLength={128} onChange={(event) => setQuery(event.target.value)} /></label>
        <button type="submit" className="slice-button">Search</button>
      </form>
      {loading ? <p className="slice-state" role="status">Loading eligible assets…</p> : assets.length ? <div className="slice-choice-list" role="radiogroup" aria-label="Eligible assets">{assets.map((asset) => <label key={asset.id} className={`slice-choice ${selectedId === asset.id ? 'is-selected' : ''}`}><input type="radio" name="asset-to-link" checked={selectedId === asset.id} onChange={() => setSelectedId(asset.id)} /><span><strong>{asset.name}</strong><small>{asset.hostname || 'No hostname'} · {asset.ip_address || 'No IP'} · {asset.asset_type} · {asset.criticality}</small></span></label>)}</div> : <p className="slice-state">No active unlinked assets match. You can register an asset manually or from this VM.</p>}
      <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={onClose}>Cancel</button><button type="button" className="slice-primary" disabled={!selected || loading} onClick={() => setConfirming(true)}>Review link</button></div>
    </> : <>
      <div className="slice-confirm-panel"><strong>Link {selected?.name} to {vm.display_name || vm.name}?</strong><p>This creates an explicit one-to-one association. It does not change either record or the VM power state.</p></div>
      <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={() => setConfirming(false)} disabled={busy}>Back</button><button type="button" className="slice-primary" onClick={confirmLink} disabled={busy}>{busy ? 'Linking…' : 'Confirm link'}</button></div>
    </>}
  </Dialog>;
}

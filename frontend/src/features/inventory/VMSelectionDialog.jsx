import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { Dialog } from '../../components/ui/Dialog.jsx';

/** @param {{open: boolean, asset: import('../../types').AssetRecord, onClose: () => void, onLink: (vm: import('../../types').VMRecord) => Promise<void>}} props */
export default function VMSelectionDialog({ open, asset, onClose, onLink }) {
  const [items, setItems] = useState(/** @type {import('../../types').VMRecord[]} */ ([]));
  const [input, setInput] = useState('');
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
    const params = new URLSearchParams({ page: '1', page_size: '100', unlinked_only: 'true' });
    if (search) params.set('search', search);
    try {
      const result = /** @type {{items: import('../../types').VMRecord[]}} */ (await api(`/api/v1/inventory/vms?${params}`, { signal }));
      setItems(result.items);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Eligible virtual machines could not be loaded.'));
    } finally { if (!signal?.aborted) setLoading(false); }
  }, [open, search]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);
  const selected = items.find((vm) => vm.id === selectedId) || null;
  async function confirmLink() {
    if (!selected || locksRef.current.has(selected.id)) return;
    locksRef.current.add(selected.id);
    setBusy(true);
    setError('');
    try { await onLink(selected); }
    catch (reason) { setError(errorMessage(reason, 'The virtual machine could not be linked.')); }
    finally { setBusy(false); locksRef.current.delete(selected.id); }
  }

  return <Dialog open={open} title="Link virtual machine" description={`Choose an unlinked discovered VM for asset ${asset.name}. This association is explicit and does not change power state.`} closeDisabled={busy} onClose={onClose}>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {!confirming ? <>
      <form className="slice-toolbar" onSubmit={(event) => { event.preventDefault(); setSearch(input.trim()); setSelectedId(null); }}><label className="slice-filter">Search VM name or provider identity<input value={input} maxLength={128} onChange={(event) => setInput(event.target.value)} /></label><button className="slice-button">Search</button></form>
      {loading ? <p className="slice-state" role="status">Loading unlinked VMs…</p> : items.length ? <div className="slice-choice-list" role="radiogroup" aria-label="Unlinked virtual machines">{items.map((vm) => <label key={vm.id} className={`slice-choice ${selectedId === vm.id ? 'is-selected' : ''}`}><input type="radio" name="vm-to-link" checked={selectedId === vm.id} onChange={() => setSelectedId(vm.id)} /><span><strong>{vm.display_name || vm.name}</strong><small>{vm.provider} · {vm.observed_status}{vm.stale ? ' · stale' : ''} · {vm.identifier}</small></span></label>)}</div> : <p className="slice-state">No unlinked VM records match. Refresh provider inventory first if a VM is missing.</p>}
      <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={onClose}>Cancel</button><button type="button" className="slice-primary" disabled={!selected || loading} onClick={() => setConfirming(true)}>Review link</button></div>
    </> : <>
      <div className="slice-confirm-panel"><strong>Link {selected?.display_name || selected?.name} to {asset.name}?</strong><p>The link is one-to-one. It will not modify the Asset, VM, provider state or either record’s lifecycle.</p></div>
      <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={() => setConfirming(false)} disabled={busy}>Back</button><button type="button" className="slice-primary" onClick={confirmLink} disabled={busy}>{busy ? 'Linking…' : 'Confirm link'}</button></div>
    </>}
  </Dialog>;
}

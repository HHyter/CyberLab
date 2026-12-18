import { useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { runSingleFlight } from '../../utils/actions.js';
import { Dialog } from '../../components/ui/Dialog.jsx';

/** @param {{vm: import('../../types').VMRecord | null, onClose: () => void, onCreated: (assetId: number) => void}} props */
export default function AssetRegistrationDialog({ vm, onClose, onCreated }) {
  const [name, setName] = useState(vm?.display_name || vm?.name || '');
  const [hostname, setHostname] = useState('');
  const [ipAddress, setIpAddress] = useState('');
  const [assetType, setAssetType] = useState(/** @type {import('../../types').AssetType} */ ('server'));
  const [criticality, setCriticality] = useState(/** @type {import('../../types').Criticality} */ ('unknown'));
  const [description, setDescription] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const locksRef = useRef(new Set());

  if (!vm) return null;
  const selectedVm = vm;

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submit(event) {
    event.preventDefault();
    await runSingleFlight(locksRef.current, `asset-from-vm:${selectedVm.id}`, async () => {
      setBusy(true);
      setError('');
      try {
        const asset = await api(`/api/v1/inventory/vms/${selectedVm.id}/asset`, {
          method: 'POST',
          body: JSON.stringify({
            name: name.trim(),
            hostname: hostname.trim() || null,
            ip_address: ipAddress.trim() || null,
            asset_type: assetType,
            criticality,
            description: description.trim() || null,
          }),
        });
        onCreated(asset.id);
      } catch (reason) {
        setError(errorMessage(reason, 'The asset could not be created from this VM.'));
      } finally {
        setBusy(false);
      }
    });
  }

  return <Dialog open title="Register asset from VM" description="Creates an Asset and links it to this VM atomically. Guest hostname and IP are left blank unless you enter verified values." closeDisabled={busy} onClose={onClose}>
    <div className="slice-discovered-summary"><strong>{selectedVm.display_name || selectedVm.name}</strong><span>{selectedVm.provider} · provider identifier <code>{selectedVm.identifier}</code></span><span>Current OS field: {selectedVm.os_type || 'Unknown; no guest OS probe was performed'}</span></div>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    <form className="slice-form slice-dialog-form" onSubmit={submit}>
      <label>Asset name<input required minLength={1} maxLength={160} autoFocus value={name} onChange={(event) => setName(event.target.value)} /></label>
      <label>Hostname, if verified<input maxLength={253} autoComplete="off" value={hostname} onChange={(event) => setHostname(event.target.value)} /></label>
      <label>IP address, if verified<input maxLength={45} autoComplete="off" value={ipAddress} onChange={(event) => setIpAddress(event.target.value)} /></label>
      <label>Type<select value={assetType} onChange={(event) => setAssetType(/** @type {import('../../types').AssetType} */ (event.target.value))}>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((value) => <option key={value} value={value}>{value.replace('_', ' ')}</option>)}</select></label>
      <label>Criticality<select value={criticality} onChange={(event) => setCriticality(/** @type {import('../../types').Criticality} */ (event.target.value))}>{['unknown', 'low', 'medium', 'high', 'critical'].map((value) => <option key={value}>{value}</option>)}</select></label>
      <label className="slice-dialog-wide">Description<textarea maxLength={4000} rows={3} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
      <div className="slice-dialog-actions slice-dialog-wide"><button type="button" className="slice-button" onClick={onClose} disabled={busy}>Cancel</button><button className="slice-primary" disabled={busy}>{busy ? 'Creating and linking…' : 'Create and link asset'}</button></div>
    </form>
  </Dialog>;
}

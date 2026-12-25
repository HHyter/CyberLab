import { useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { availableVmActions, vmActionUnavailableMessage } from '../../utils/actions.js';
import { ConfirmDialog } from '../../components/ui/Dialog.jsx';

/** @param {{vm: import('../../types').VMRecord, canOperate: boolean, providerAvailable: boolean, providerReason?: string | null, onQueued?: () => void, compact?: boolean}} props */
export default function LifecycleControls({ vm, canOperate, providerAvailable, providerReason, onQueued, compact = false }) {
  const [pending, setPending] = useState(/** @type {{action: import('../../types').VMAction, label: string, warning: string, idempotencyKey: string} | null} */ (null));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const locksRef = useRef(new Set());
  const pendingTriggerRef = useRef(/** @type {HTMLButtonElement | null} */ (null));
  const actions = availableVmActions(vm, canOperate, providerAvailable);

  /** @param {import('../../types').VMAction} action @param {string} label @param {HTMLButtonElement} trigger */
  async function request(action, label, trigger) {
    if (locksRef.current.has(action)) return;
    locksRef.current.add(action);
    pendingTriggerRef.current = trigger;
    setBusy(true);
    setError('');
    setNotice('');
    let warning = '';
    if (action === 'start' || action === 'restart') {
      try {
        const host = await api('/api/v1/monitoring/host?page=1&page_size=1');
        if (vm.ram_mb != null && host.memory_available_mb != null && vm.ram_mb > host.memory_available_mb) {
          warning = `The VM has ${vm.ram_mb} MB of configured RAM, while this host currently reports ${host.memory_available_mb} MB available. This is advisory; the hypervisor decides whether startup can proceed.`;
        }
      } catch {
        warning = 'Current host memory availability could not be checked. The hypervisor will decide whether startup can proceed.';
      }
    }
    if (action === 'restart') {
      warning = `${warning ? `${warning} ` : ''}Restart requests a graceful shutdown first. CyberLab will start the VM only after the provider confirms it is stopped; an unconfirmed transition will be marked uncertain and will not be retried automatically.`;
    }
    setPending({ action, label, warning, idempotencyKey: window.crypto.randomUUID() });
    setBusy(false);
    locksRef.current.delete(action);
  }

  async function confirm() {
    if (!pending) return;
    const action = pending.action;
    if (!await lock(action)) return;
    setBusy(true);
    setError('');
    try {
      const job = await api(`/api/v1/jobs/vms/${vm.id}`, {
        method: 'POST',
        headers: { 'Idempotency-Key': pending.idempotencyKey },
        body: JSON.stringify({ action }),
      });
      setNotice(`Job ${job.id.slice(0, 8)} was queued. Its result is available in VM Jobs.`);
      setPending(null);
      onQueued?.();
    } catch (reason) {
      setError(errorMessage(reason, 'The VM action could not be queued. Refresh the provider observation before trying again.'));
    } finally {
      setBusy(false);
      unlock(action);
    }
  }

  /** @param {import('../../types').VMAction} action */
  async function lock(action) {
    if (locksRef.current.has(action)) return false;
    locksRef.current.add(action);
    return true;
  }
  /** @param {import('../../types').VMAction} action */
  function unlock(action) { locksRef.current.delete(action); }

  return <div className="slice-lifecycle-controls">
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {notice && <div className="slice-success" role="status">{notice}</div>}
    {actions.length ? actions.map(({ action, label }) => <button key={action} type="button" className={compact ? 'slice-link' : 'slice-button'} disabled={busy || Boolean(pending)} onClick={(event) => request(action, label, event.currentTarget)}>{busy && !pending ? 'Checking host…' : label}</button>) : <span className="slice-muted" title={vmActionUnavailableMessage(vm, canOperate, providerAvailable, providerReason)}>{vmActionUnavailableMessage(vm, canOperate, providerAvailable, providerReason)}</span>}
    <ConfirmDialog
      open={Boolean(pending)}
      title={`${pending?.label || 'VM action'}: ${vm.display_name || vm.name}`}
      message={`${pending?.warning ? `${pending.warning} ` : ''}This will queue a ${pending?.label?.toLowerCase() || 'VM'} job for ${vm.provider}. Check the current observation before confirming.`}
      confirmLabel={`Queue ${pending?.label || 'action'}`}
      busy={busy}
      returnFocusTarget={pendingTriggerRef.current}
      onCancel={() => setPending(null)}
      onConfirm={confirm}
    />
  </div>;
}

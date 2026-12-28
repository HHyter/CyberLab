import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight } from '../../utils/actions.js';
import { canCloseUnconfirmedJob } from '../../utils/jobs.js';
import { startJobsPolling } from '../../utils/jobsPolling.js';
import './jobs.css';
/** @typedef {import('../../types').VMJobRecord} VMJobRecord */

const ACTIVE = new Set(['queued', 'running']);
/** @type {import('../../types').VMJobStatus[]} */
const STATUSES = ['queued', 'running', 'succeeded', 'failed', 'cancelled', 'uncertain'];

/** @param {VMJobRecord} job */
function displayError(job) {
  if (job.error_code === 'operator_closed_unconfirmed') return 'The operator recorded a fresh VM observation; the original command outcome remains unknown.';
  if (job.error_code === 'authorization_revoked') return 'The actor no longer has permission.';
  if (job.error_code === 'state_verification_pending') return 'The provider accepted the action, but completion could not be verified.';
  if (job.status === 'uncertain' && job.error_code === 'provider_timeout' && !job.result?.phase) return 'The timeout phase was not recorded, so its cause cannot be determined.';
  if (job.result?.phase === 'provider_command_timeout') return 'The provider command timed out after dispatch began.';
  if (job.result?.phase === 'state_verification') return 'The provider accepted the command, but final state verification timed out.';
  if (job.result?.phase === 'dispatch_attempted_unknown') return 'Provider dispatch began, but its outcome could not be determined.';
  if (job.result?.phase === 'pre_dispatch_unknown') return 'The worker failed before provider dispatch; verify the current observation.';
  return job.error_code || '—';
}

/** @param {{permissions: string[], navigate: (path: string) => void}} props */
export default function JobsPage({ permissions, navigate }) {
  const [jobs, setJobs] = useState(/** @type {VMJobRecord[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState(/** @type {import('../../types').VMJobStatus | ''} */ (''));
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const inFlightRef = useRef(new Set());
  const canOperate = permissions.includes('vm:operate');
  const canSync = permissions.includes('inventory:sync');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    const query = new URLSearchParams({ page: String(page), page_size: '25' });
    if (status) query.set('status', status);
    try {
      const result = await api(`/api/v1/jobs?${query}`, { signal });
      setJobs(result.items);
      setTotal(result.total);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Job records could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [page, status]);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const hasActiveJobs = jobs.some((job) => ACTIVE.has(job.status));
  useEffect(() => {
    return startJobsPolling(hasActiveJobs, async (signal) => { await load(signal); });
  }, [hasActiveJobs, load]);

  /** @param {VMJobRecord} job */
  async function cancel(job) {
    await runSingleFlight(inFlightRef.current, `job-cancel:${job.id}`, async () => {
    await confirmThenRun(`Cancel queued VM job ${job.id.slice(0, 8)}? No provider command will be dispatched.`, async () => {
    setBusy(job.id);
    setError('');
    setNotice('');
    try {
      await api(`/api/v1/jobs/${job.id}/cancel`, { method: 'POST', body: '{}' });
      setNotice('Queued job cancelled. No provider command was dispatched.');
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The job could not be cancelled.'));
    } finally {
      setBusy('');
    }
    });
    });
  }

  /** @param {VMJobRecord} job */
  async function refreshUncertainObservation(job) {
    if (!canSync || job.status !== 'uncertain') return;
    await runSingleFlight(inFlightRef.current, `job-reconcile:${job.id}`, async () => {
      setBusy(`reconcile:${job.id}`);
      setError('');
      setNotice('');
      try {
        await api('/api/v1/inventory/sync', { method: 'POST', body: '{}' });
        setNotice(`Provider observations refreshed for review. Job ${job.id.slice(0, 8)} remains uncertain; no retry was submitted.`);
        await load();
      } catch (reason) {
        setError(errorMessage(reason, 'Provider observations could not be refreshed. The uncertain job was not retried.'));
      } finally {
        setBusy('');
      }
    });
  }

  /** @param {VMJobRecord} job */
  async function closeUnconfirmed(job) {
    if (!canOperate || !canCloseUnconfirmedJob(job)) return;
    await runSingleFlight(inFlightRef.current, `job-close-unconfirmed:${job.id}`, async () => {
      await confirmThenRun(
        `Close VM job ${job.id.slice(0, 8)} as unconfirmed? First review the fresh provider state for ${job.vm_name}. This records that completion could not be proven, sends no VM command and never retries the original action.`,
        async () => {
          setBusy(`resolve:${job.id}`);
          setError('');
          setNotice('');
          try {
            await api(`/api/v1/jobs/${job.id}/resolve-unconfirmed`, {
              method: 'POST',
              body: JSON.stringify({ acknowledge_unconfirmed: true }),
            });
            setNotice(`Job ${job.id.slice(0, 8)} was closed as unconfirmed. No VM command was sent; review the current provider state before queuing another operation.`);
            await load();
          } catch (reason) {
            setError(errorMessage(reason, 'The uncertain job could not be closed. Refresh provider observations and review the current state.'));
          } finally {
            setBusy('');
          }
        },
      );
    });
  }

  const pageCount = Math.max(1, Math.ceil(total / 25));

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">DURABLE OPERATIONS</p><h1>VM jobs</h1><p className="slice-muted">Persistent job state comes from PostgreSQL. An uncertain result is never retried automatically.</p></div><span className="slice-count">{total} jobs</span></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>Operation queue</h2><p>Active jobs refresh every five seconds; polling stops when this page unmounts or jobs reach a terminal state.</p></div><button className="slice-button" onClick={() => load()} disabled={loading}>Refresh</button></div>
        <label className="slice-filter">Filter by status<select value={status} onChange={(event) => { setPage(1); setStatus(/** @type {import('../../types').VMJobStatus | ''} */ (event.target.value)); }}><option value="">All statuses</option>{STATUSES.map((item) => <option key={item}>{item}</option>)}</select></label>
        {loading && !jobs.length ? <div className="slice-state" role="status">Loading job history…</div> : jobs.length === 0 ? <div className="slice-state">No jobs have been submitted.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Job</th><th>VM</th><th>Action</th><th>Status</th><th>State</th><th>Result</th><th>Created</th><th>Control</th></tr></thead><tbody>{jobs.map((job) => <tr key={job.id}>
          <td><code>{job.id.slice(0, 8)}</code><small className="slice-subline">Attempt {job.attempt_count} · request {job.request_id.slice(0, 8)}</small></td>
          <td><button className="slice-link" onClick={() => navigate(`/vms/${job.vm_id}`)}>{job.vm_name}</button><small className="slice-subline">{job.vm_provider} · ID {job.vm_id}</small><small className="slice-subline"><code>{job.vm_identifier}</code></small></td><td>{job.action.replaceAll('_', ' ')}</td><td><span className={`slice-status ${job.status === 'succeeded' ? 'is-active' : 'is-disabled'}`}>{job.status}</span></td>
          <td>{job.state_before || '—'} → {job.state_after || '—'}<small className="slice-subline">Current observation: {job.vm_observed_status}{job.vm_stale ? ' · stale' : ''} · {job.vm_observed_at ? new Date(job.vm_observed_at).toLocaleString() : 'never'}</small></td><td>{job.human_result}<small className="slice-subline">{displayError(job)}</small>{job.status === 'uncertain' && <small className="slice-subline">Refresh provider observations first. An operator can then close this job as unconfirmed after reviewing the current VM state; this never marks it successful or retries it.</small>}</td><td>{new Date(job.created_at).toLocaleString()}<small className="slice-subline">Started {job.started_at ? new Date(job.started_at).toLocaleString() : 'not started'}</small><small className="slice-subline">Finished {job.finished_at ? new Date(job.finished_at).toLocaleString() : 'not finished'}</small>{job.duration_ms != null && <small className="slice-subline">Duration {(job.duration_ms / 1000).toFixed(1)} seconds</small>}</td>
          <td><div className="slice-row-actions">
            {canOperate && job.status === 'queued' && <button className="slice-link danger" disabled={busy === job.id} onClick={() => cancel(job)}>{busy === job.id ? 'Cancelling…' : 'Cancel'}</button>}
            {job.status === 'uncertain' && canSync && <button className="slice-link" disabled={busy.startsWith('reconcile:')} onClick={() => refreshUncertainObservation(job)}>{busy === `reconcile:${job.id}` ? 'Refreshing…' : 'Refresh observations'}</button>}
            {job.status === 'uncertain' && canOperate && canCloseUnconfirmedJob(job) && <button className="slice-link danger" disabled={busy.startsWith('resolve:')} onClick={() => void closeUnconfirmed(job)}>{busy === `resolve:${job.id}` ? 'Closing…' : 'Close as unconfirmed'}</button>}
            {job.status === 'uncertain' && canOperate && !canCloseUnconfirmedJob(job) && <span className="slice-muted">{!job.vm_provider_available ? 'Provider unavailable; refresh after it reconnects.' : job.vm_stale || !job.vm_observed_at ? 'Refresh provider observations first.' : job.vm_observed_status === 'unknown' ? 'Provider state is unknown; cannot reconcile safely.' : 'A fresh concrete observation after this job is required.'}</span>}
            {job.status === 'uncertain' && !canSync && !canOperate && <span className="slice-muted">Requires VM operation permission</span>}
            {job.status !== 'uncertain' && job.status !== 'queued' && <span className="slice-muted">—</span>}
          </div></td>
        </tr>)}</tbody></table></div>}
        <div className="slice-pagination"><span>{total} records</span><div><button className="slice-button" disabled={page <= 1 || loading} onClick={() => setPage((current) => Math.max(1, current - 1))}>Previous</button><span>Page {page} of {pageCount}</span><button className="slice-button" disabled={page >= pageCount || loading} onClick={() => setPage((current) => Math.min(pageCount, current + 1))}>Next</button></div></div>
      </section>
    </div>
  );
}

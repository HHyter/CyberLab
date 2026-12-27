import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { startRecursivePolling } from '../../utils/polling.js';
import { buildManualSimulationResult, buildSimulationTimeline, formatSimulationTimestamp } from './simulationFormatters.js';

/** @typedef {{id:number,code:string,title:string,description:string,expected_signal:string,enabled:boolean}} Scenario */
/** @typedef {{id:number,provider:string,name:string,display_name:string|null,observed_status:string,stale:boolean}} VMOption */
/** @typedef {{alert_id:number,rule_id:string,severity:string,event_at:string,agent_name:string|null,match_signals:string[],match_reason:string}} AlertSuggestion */
/** @typedef {{id:number,scenario_id:number,scenario_title:string,user_id:number,status:'planned'|'running'|'completed'|'cancelled',source_vm_id:number,source_vm_name:string,target_vm_id:number,target_vm_name:string,started_at:string|null,ended_at:string|null,created_at:string,alerts:{alert_id:number,rule_id:string,severity:string,event_at:string|null,notification_at:string|null,match_method:string,match_reason:string,linked_at:string}[],result:{detected:boolean|null,detection_latency_ms:number|null,notification_latency_ms:number|null,evidence_source:string,notes:string|null}|null}} Simulation */

const unknownValue = 'Unknown';

/** @param {{canManage:boolean}} props */
function SimulationsPage({ canManage }) {
  const [scenarios, setScenarios] = useState(/** @type {Scenario[]} */ ([]));
  const [vms, setVms] = useState(/** @type {VMOption[]} */ ([]));
  const [sessions, setSessions] = useState(/** @type {Simulation[]} */ ([]));
  const [suggestions, setSuggestions] = useState(/** @type {Record<number,AlertSuggestion[]>} */ ({}));
  const [suggestionLoading, setSuggestionLoading] = useState(/** @type {Record<number,boolean>} */ ({}));
  const suggestionRequestsRef = useRef(new Set());
  const [scenarioId, setScenarioId] = useState('');
  const [sourceId, setSourceId] = useState('');
  const [targetId, setTargetId] = useState('');
  const [alertIds, setAlertIds] = useState(/** @type {Record<number,string>} */ ({}));
  const [reasons, setReasons] = useState(/** @type {Record<number,string>} */ ({}));
  const [manualDetected, setManualDetected] = useState(/** @type {Record<number,''|'yes'|'no'>} */ ({}));
  const [manualNotes, setManualNotes] = useState(/** @type {Record<number,string>} */ ({}));
  const [busy, setBusy] = useState('');
  const actionInFlightRef = useRef(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const [scenarioData, vmData, sessionData] = await Promise.all([
        api('/api/v1/scenarios', { signal }),
        api('/api/v1/inventory/vms?page=1&page_size=100', { signal }),
        api('/api/v1/simulations?page=1&page_size=100', { signal }),
      ]);
      if (signal?.aborted) return;
      const loadedSessions = /** @type {{items:Simulation[]}} */ (sessionData).items;
      setScenarios(/** @type {Scenario[]} */ (scenarioData));
      setVms(/** @type {{items:VMOption[]}} */ (vmData).items);
      setSessions(loadedSessions);
      setSuggestions({});
      setSuggestionLoading(Object.fromEntries(
        loadedSessions.filter((simulation) => simulation.status === 'running').map((simulation) => [simulation.id, true]),
      ));
      setError('');
    } catch (cause) {
      if (!isAbortError(cause)) setError(errorMessage(cause, 'Simulation data could not be loaded from the API.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  useEffect(() => {
    if (!canManage) return undefined;
    const activeSessions = sessions.filter((simulation) => simulation.status === 'running');
    if (!activeSessions.length) return undefined;
    const controller = new AbortController();
    /** @param {AbortSignal} signal */
    const refreshSuggestions = async (signal) => {
      for (const simulation of activeSessions) {
        if (signal.aborted) return;
        if (suggestionRequestsRef.current.has(simulation.id)) continue;
        suggestionRequestsRef.current.add(simulation.id);
        try {
          const data = await api(`/api/v1/simulations/${simulation.id}/alert-suggestions`, { signal });
          if (!signal.aborted) {
            setSuggestions((current) => ({ ...current, [simulation.id]: /** @type {AlertSuggestion[]} */ (data) }));
          }
        } catch (cause) {
          if (!isAbortError(cause) && !signal.aborted) {
            setError(errorMessage(cause, 'Matching alert suggestions could not be loaded.'));
          }
        } finally {
          suggestionRequestsRef.current.delete(simulation.id);
          if (!signal.aborted) {
            setSuggestionLoading((current) => ({ ...current, [simulation.id]: false }));
          }
        }
      }
    };
    void refreshSuggestions(controller.signal);
    const stopPolling = startRecursivePolling(30_000, refreshSuggestions);
    return () => {
      controller.abort();
      stopPolling();
    };
  }, [canManage, sessions]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function createSession(event) {
    event.preventDefault();
    if (!canManage || actionInFlightRef.current || !scenarioId || !sourceId || !targetId || sourceId === targetId) return;
    actionInFlightRef.current = true;
    setBusy('create');
    setError('');
    try {
      await api('/api/v1/simulations', {
        method: 'POST',
        body: JSON.stringify({ scenario_id: Number(scenarioId), source_vm_id: Number(sourceId), target_vm_id: Number(targetId) }),
      });
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'The recording session could not be created.'));
    } finally {
      actionInFlightRef.current = false;
      setBusy('');
    }
  }

  /** @param {Simulation} simulation @param {'start'|'finish'|'finish-confirmed'|'finish-manual'|'cancel'} action @param {{detected:boolean,notes:string}|undefined} [manualResult] */
  async function transition(simulation, action, manualResult) {
    const messages = {
      start: 'Start a manual simulation record? CyberLab stores metadata only and does not start a VM or execute attack commands.',
      finish: 'Finish this session and record an unknown result when no verified evidence is available?',
      'finish-confirmed': 'Finish this session and record detection based on an alert you explicitly confirmed for this session?',
      'finish-manual': 'Finish this session with the manual detection outcome and observation notes you entered? No alert correlation or latency will be inferred.',
      cancel: 'Cancel this recording session?',
    };
    if (!canManage || actionInFlightRef.current || !window.confirm(messages[action])) return;
    actionInFlightRef.current = true;
    setBusy(`${action}-${simulation.id}`);
    setError('');
    try {
      const body = action === 'finish-confirmed'
        ? { result: { evidence_source: 'correlated_alert', detected: true } }
        : action === 'finish-manual'
          ? buildManualSimulationResult(manualResult?.detected ?? null, manualResult?.notes || '')
        : action === 'finish' ? { result: { evidence_source: 'unknown' } } : undefined;
      if (action === 'finish-manual' && !body) {
        setError('Choose whether detection was observed and enter observation notes before finishing.');
        return;
      }
      const endpointAction = action === 'finish-confirmed' ? 'finish' : action;
      await api(`/api/v1/simulations/${simulation.id}/${endpointAction}`, {
        method: 'POST',
        ...(body ? { body: JSON.stringify(body) } : {}),
      });
      if (action === 'finish-manual') {
        setManualDetected((current) => ({ ...current, [simulation.id]: '' }));
        setManualNotes((current) => ({ ...current, [simulation.id]: '' }));
      }
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'The recording session could not be updated.'));
    } finally {
      actionInFlightRef.current = false;
      setBusy('');
    }
  }

  /** @param {Simulation} simulation */
  async function linkAlert(simulation) {
    const alertId = Number(alertIds[simulation.id]);
    const reason = (reasons[simulation.id] || '').trim();
    if (!canManage || actionInFlightRef.current || !Number.isSafeInteger(alertId) || alertId < 1 || !reason) return;
    actionInFlightRef.current = true;
    setBusy(`link-${simulation.id}`);
    setError('');
    try {
      await api(`/api/v1/simulations/${simulation.id}/alerts`, {
        method: 'POST',
        body: JSON.stringify({ alert_id: alertId, match_method: 'manual', match_reason: reason }),
      });
      setAlertIds((current) => ({ ...current, [simulation.id]: '' }));
      setReasons((current) => ({ ...current, [simulation.id]: '' }));
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'The alert could not be linked.'));
    } finally {
      actionInFlightRef.current = false;
      setBusy('');
    }
  }

  /** @param {Simulation} simulation */
  async function findSuggestions(simulation) {
    if (!canManage || actionInFlightRef.current || suggestionRequestsRef.current.has(simulation.id)) return;
    actionInFlightRef.current = true;
    suggestionRequestsRef.current.add(simulation.id);
    setBusy(`suggestions-${simulation.id}`);
    setSuggestionLoading((current) => ({ ...current, [simulation.id]: true }));
    setError('');
    try {
      const data = await api(`/api/v1/simulations/${simulation.id}/alert-suggestions`);
      setSuggestions((current) => ({ ...current, [simulation.id]: /** @type {AlertSuggestion[]} */ (data) }));
    } catch (cause) {
      setError(errorMessage(cause, 'Matching alert suggestions could not be loaded.'));
    } finally {
      actionInFlightRef.current = false;
      suggestionRequestsRef.current.delete(simulation.id);
      setSuggestionLoading((current) => ({ ...current, [simulation.id]: false }));
      setBusy('');
    }
  }

  /** @param {Simulation} simulation @param {AlertSuggestion} suggestion */
  async function confirmSuggestion(simulation, suggestion) {
    if (!canManage || actionInFlightRef.current || !window.confirm(`Confirm and link alert #${suggestion.alert_id}? ${suggestion.match_reason}`)) return;
    actionInFlightRef.current = true;
    setBusy(`confirm-${simulation.id}`);
    setError('');
    try {
      await api(`/api/v1/simulations/${simulation.id}/alerts/confirm`, {
        method: 'POST',
        body: JSON.stringify({ alert_id: suggestion.alert_id }),
      });
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'The suggested alert could not be confirmed.'));
    } finally {
      actionInFlightRef.current = false;
      setBusy('');
    }
  }

  /** @param {Simulation} simulation */
  function hasTimestampedManualEvidence(simulation) {
    if (!simulation.started_at) return false;
    const startedAt = Date.parse(simulation.started_at);
    const now = Date.now();
    return simulation.alerts.some((alert) => {
      const eventAt = alert.event_at ? Date.parse(alert.event_at) : Number.NaN;
      return alert.match_method === 'manual' && Number.isFinite(eventAt) && eventAt >= startedAt && eventAt <= now;
    });
  }

  if (loading) return <div className="slice-loading" role="status">Loading simulation data…</div>;
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY VALIDATION</p><h1>Simulation evidence</h1><p className="slice-muted">Plan sessions, record observations and link existing evidence. This interface does not run payloads, commands or network actions, and does not control VMs.</p></div><span className="slice-count">{sessions.length} {sessions.length === 1 ? 'session' : 'sessions'}</span></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {!canManage && <div className="slice-panel"><p className="slice-muted">Your account can view only sessions that you created.</p></div>}
    {canManage && <section className="slice-panel">
      <div className="slice-panel-heading"><div><h2>Plan a recording session</h2><p>Planning does not change VM state.</p></div></div>
      <form className="slice-form" onSubmit={createSession}>
        <label>Scenario<select required value={scenarioId} onChange={(event) => setScenarioId(event.target.value)}><option value="">Select a scenario</option>{scenarios.filter((item) => item.enabled).map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
        <label>Source VM<select required value={sourceId} onChange={(event) => setSourceId(event.target.value)}><option value="">Select a source VM</option>{vms.map((item) => <option key={item.id} value={item.id}>{item.display_name || item.name} · {item.provider} · {item.observed_status}{item.stale ? ' · stale' : ''}</option>)}</select></label>
        <label>Target VM<select required value={targetId} onChange={(event) => setTargetId(event.target.value)}><option value="">Select a target VM</option>{vms.filter((item) => String(item.id) !== sourceId).map((item) => <option key={item.id} value={item.id}>{item.display_name || item.name} · {item.provider} · {item.observed_status}{item.stale ? ' · stale' : ''}</option>)}</select></label>
        <button className="slice-primary" type="submit" disabled={Boolean(busy) || sourceId === targetId}>Create recording session</button>
      </form>
    </section>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Sessions and evidence</h2><p>Results and timings without verified evidence remain unknown.</p></div><button className="slice-button" type="button" onClick={() => void load()} disabled={Boolean(busy)}>Refresh</button></div>
      {!sessions.length ? <div className="slice-state">No recording sessions match this account.</div> : <div className="slice-simulation-list">{sessions.map((simulation) => <article className="slice-simulation-card" key={simulation.id}>
        <div className="slice-simulation-heading"><div><h3>{simulation.scenario_title}</h3><span className="slice-role-tag">{simulation.status}</span></div><span className="slice-muted">Session #{simulation.id}</span></div>
        <dl className="slice-definition"><div><dt>Recorded source VM</dt><dd>{simulation.source_vm_name}</dd></div><div><dt>Recorded target VM</dt><dd>{simulation.target_vm_name}</dd></div><div><dt>Started / ended (UTC)</dt><dd>{formatSimulationTimestamp(simulation.started_at)} / {formatSimulationTimestamp(simulation.ended_at)}</dd></div><div><dt>Detected</dt><dd>{simulation.result?.detected == null ? unknownValue : simulation.result.detected ? 'Yes' : 'No'}</dd></div><div><dt>Time from session start to alert</dt><dd>{simulation.result?.detection_latency_ms == null ? unknownValue : `${simulation.result.detection_latency_ms} ms`}</dd></div><div><dt>Time from alert to notification record</dt><dd>{simulation.result?.notification_latency_ms == null ? unknownValue : `${simulation.result.notification_latency_ms} ms`}</dd></div><div><dt>Evidence source</dt><dd>{simulation.result?.evidence_source || unknownValue}</dd></div><div><dt>Observation notes</dt><dd>{simulation.result?.notes || unknownValue}</dd></div></dl>
        <section aria-label={`Evidence timeline for session ${simulation.id}`}><h4>Evidence timeline</h4><ol className="slice-simulation-timeline">{buildSimulationTimeline(simulation).map((event) => <li key={`${simulation.id}-${event.key}`}><time dateTime={event.timestamp}>{formatSimulationTimestamp(event.timestamp)}</time><span><strong>{event.label}</strong><small>{event.detail}</small></span></li>)}</ol></section>
        {canManage && <div className="slice-row-actions slice-simulation-actions">
          {simulation.status === 'planned' && <button className="slice-link" disabled={Boolean(busy)} onClick={() => void transition(simulation, 'start')}>Start recording</button>}
          {simulation.status === 'running' && <button className="slice-link" disabled={Boolean(busy)} onClick={() => void transition(simulation, 'finish')}>Finish with unknown result</button>}
          {simulation.status === 'running' && simulation.alerts.some((alert) => alert.match_method === 'confirmed_source') && <button className="slice-link" disabled={Boolean(busy)} onClick={() => void transition(simulation, 'finish-confirmed')}>Finish with confirmed alert</button>}
          {simulation.status === 'running' && (hasTimestampedManualEvidence(simulation) ? <form className="slice-inline-form" aria-label={`Manual result for session ${simulation.id}`} onSubmit={(event) => { event.preventDefault(); void transition(simulation, 'finish-manual', { detected: manualDetected[simulation.id] === 'yes', notes: manualNotes[simulation.id] || '' }); }}>
            <p className="slice-muted">Manual outcomes require a linked alert with a source timestamp inside this session. Latency remains Unknown unless confirmed timestamped evidence is used.</p>
            <label>Observed detection outcome<select required value={manualDetected[simulation.id] || ''} onChange={(event) => setManualDetected((current) => ({ ...current, [simulation.id]: /** @type {''|'yes'|'no'} */ (event.target.value) }))}><option value="">Select observed outcome</option><option value="yes">Detection observed</option><option value="no">No detection observed</option></select></label>
            <label>Observation notes<textarea required maxLength={2000} value={manualNotes[simulation.id] || ''} onChange={(event) => setManualNotes((current) => ({ ...current, [simulation.id]: event.target.value }))} placeholder="Describe the operator's observation. Do not enter inferred timings." /></label>
            <button className="slice-button" type="submit" disabled={Boolean(busy) || !manualDetected[simulation.id] || !(manualNotes[simulation.id] || '').trim()}>Finish with manual observation</button>
          </form> : <p className="slice-muted">Manual result unavailable: link an alert with a source timestamp inside this session first. Without timestamped evidence, finish with an unknown result.</p>)}
          {(simulation.status === 'planned' || simulation.status === 'running') && <button className="slice-link danger" disabled={Boolean(busy)} onClick={() => void transition(simulation, 'cancel')}>Cancel</button>}
          {(simulation.status === 'running' || simulation.status === 'completed') && <button className="slice-button" disabled={Boolean(busy) || Boolean(suggestionLoading[simulation.id])} onClick={() => void findSuggestions(simulation)}>{suggestionLoading[simulation.id] ? 'Checking matching alerts…' : suggestions[simulation.id] ? 'Refresh matching alerts' : 'Find matching alerts'}</button>}
          {suggestions[simulation.id] && <div className="slice-state" aria-label={`Matching alerts for session ${simulation.id}`}>
            {suggestions[simulation.id].length === 0 ? <p role="status">No alerts matched the session time and linked VM identity.</p> : <ul>{suggestions[simulation.id].map((suggestion) => <li key={suggestion.alert_id}>Alert #{suggestion.alert_id} · {suggestion.rule_id} · {suggestion.severity} · {formatSimulationTimestamp(suggestion.event_at)} · {suggestion.match_reason} <button className="slice-link" type="button" disabled={Boolean(busy)} onClick={() => void confirmSuggestion(simulation, suggestion)}>Confirm and link</button></li>)}</ul>}
          </div>}
          {(simulation.status === 'running' || simulation.status === 'completed') && <form className="slice-inline-form" onSubmit={(event) => { event.preventDefault(); void linkAlert(simulation); }}><label>Alert ID<input aria-label={`Alert ID for session ${simulation.id}`} inputMode="numeric" value={alertIds[simulation.id] || ''} onChange={(event) => setAlertIds((current) => ({ ...current, [simulation.id]: event.target.value }))} /></label><label>Manual link reason<input maxLength={1000} value={reasons[simulation.id] || ''} onChange={(event) => setReasons((current) => ({ ...current, [simulation.id]: event.target.value }))} /></label><button className="slice-button" disabled={Boolean(busy) || !(reasons[simulation.id] || '').trim()}>Link alert</button></form>}
        </div>}
      </article>)}</div>}
    </section>
  </div>;
}

export default SimulationsPage;

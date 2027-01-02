import { useCallback, useEffect, useRef, useState } from 'react';
import { Bell, ShieldAlert } from 'lucide-react';
import { Dialog } from '../../components/ui/Dialog.jsx';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { isValidAgentId, isValidPositiveId } from './alertFilters.js';

/** @typedef {{id:number, manager_key:string, external_id:string, agent_id:number|null, agent_external_id:string|null, agent_name:string|null, rule_id:string, event_category:'security_event'|'system_status'|'unclassified', rule_level:number|null, severity:string, description:string, source_ip:string|null, target_ip:string|null, event_at:string|null, ingested_at:string, triage_status:'open'|'acknowledged'|'false_positive'}} SecurityAlertRecord */
/** @typedef {{items:SecurityAlertRecord[],total:number,page:number,page_size:number}} AlertPage */
/** @typedef {{manager_key:string,configuration_status:string,source_status:string,last_observed_at:string|null,last_alert_at:string|null,error_code:string|null,gap_detected:boolean,initial_history_skipped:boolean,alert_count:number,agent_count:number}} SecurityStatus */
/** @typedef {{alertId:string,severity:string,eventCategory:string,agentId:string,ruleId:string,sourceIp:string,fromAt:string,toAt:string}} AlertFilters */

const requestedAlertId = new URLSearchParams(window.location.search).get('alert_id') || '';
const EMPTY_FILTERS = Object.freeze({ alertId: '', severity: '', eventCategory: '', agentId: '', ruleId: '', sourceIp: '', fromAt: '', toAt: '' });
const INITIAL_FILTERS = Object.freeze({ ...EMPTY_FILTERS, alertId: isValidPositiveId(requestedAlertId) ? requestedAlertId : '' });

/** @param {{canTriage:boolean,canReadAudit?:boolean,canManageIncidents?:boolean}} props */
function AlertsPage({ canTriage, canReadAudit = false, canManageIncidents = false }) {
  const [alerts, setAlerts] = useState(/** @type {SecurityAlertRecord[]} */ ([]));
  const [source, setSource] = useState(/** @type {SecurityStatus|null} */ (null));
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(/** @type {number|null} */ (null));
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState(/** @type {AlertFilters} */ ({ ...INITIAL_FILTERS }));
  const [draftFilters, setDraftFilters] = useState(/** @type {AlertFilters} */ ({ ...INITIAL_FILTERS }));
  const [selectedAlertId, setSelectedAlertId] = useState(/** @type {number|null} */ (null));
  const [selectedAlert, setSelectedAlert] = useState(/** @type {SecurityAlertRecord|null} */ (null));
  const [detailError, setDetailError] = useState('');
  const triageInFlightRef = useRef(new Set());
  const detailControllerRef = useRef(/** @type {AbortController|null} */ (null));

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const status = /** @type {SecurityStatus} */ (await api('/api/v1/security/status', { signal }));
      const query = new URLSearchParams({ page: String(page), page_size: '20' });
      if (filter !== 'all') query.set('triage_status', filter);
      if (filters.alertId) query.set('alert_id', filters.alertId);
      if (filters.severity) query.set('severity', filters.severity);
      if (filters.eventCategory) query.set('event_category', filters.eventCategory);
      if (filters.agentId) query.set('agent_id', filters.agentId);
      if (filters.ruleId) query.set('rule_id', filters.ruleId);
      if (filters.sourceIp) query.set('source_ip', filters.sourceIp);
      if (filters.fromAt) query.set('from', new Date(filters.fromAt).toISOString());
      if (filters.toAt) query.set('to', new Date(filters.toAt).toISOString());
      const pageData = /** @type {AlertPage} */ (await api(`/api/v1/security/alerts?${query}`, { signal }));
      if (signal?.aborted) return;
      setSource(status);
      setAlerts(pageData.items);
      setTotal(pageData.total);
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Security data could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [filter, filters, page]);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  useEffect(() => () => detailControllerRef.current?.abort(), []);

  /** @param {number} alertId */
  async function showAlertDetails(alertId) {
    detailControllerRef.current?.abort();
    const controller = new AbortController();
    detailControllerRef.current = controller;
    setSelectedAlertId(alertId);
    setSelectedAlert(null);
    setDetailError('');
    try {
      const item = await api(`/api/v1/security/alerts/${alertId}`, { signal: controller.signal });
      if (!controller.signal.aborted) setSelectedAlert(/** @type {SecurityAlertRecord} */ (item));
    } catch (reason) {
      if (!controller.signal.aborted && !isAbortError(reason)) {
        setDetailError(errorMessage(reason, 'Alert details could not be loaded.'));
      }
    }
  }

  function closeAlertDetails() {
    detailControllerRef.current?.abort();
    detailControllerRef.current = null;
    setSelectedAlertId(null);
    setSelectedAlert(null);
    setDetailError('');
  }

  /** @param {number} id @param {'acknowledged'|'false_positive'} status */
  async function triage(id, status) {
    if (triageInFlightRef.current.has(id)) return;
    triageInFlightRef.current.add(id);
    if (status === 'false_positive' && !window.confirm('Đánh dấu cảnh báo này là false positive? Quyết định sẽ được ghi vào audit log và không thể gửi lại lần hai.')) {
      triageInFlightRef.current.delete(id);
      return;
    }
    setBusy(id);
    try {
      await api(`/api/v1/security/alerts/${id}/triage`, { method: 'POST', body: JSON.stringify({ status }) });
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The alert triage action failed.'));
    } finally {
      triageInFlightRef.current.delete(id);
      setBusy(null);
    }
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  function applyFilters(event) {
    event.preventDefault();
    const alertId = draftFilters.alertId.trim();
    if (!isValidPositiveId(alertId)) {
      setError('Alert ID phải là số nguyên dương hợp lệ.');
      return;
    }
    const agentId = draftFilters.agentId.trim();
    if (!isValidAgentId(agentId)) {
      setError('Agent ID phải là số nguyên dương hợp lệ.');
      return;
    }
    const from = draftFilters.fromAt ? new Date(draftFilters.fromAt) : null;
    const to = draftFilters.toAt ? new Date(draftFilters.toAt) : null;
    if ((from && Number.isNaN(from.valueOf())) || (to && Number.isNaN(to.valueOf()))) {
      setError('Thời gian lọc không hợp lệ.');
      return;
    }
    if (from && to && from > to) {
      setError('Thời điểm bắt đầu phải trước hoặc bằng thời điểm kết thúc.');
      return;
    }
    setError('');
    setPage(1);
    setFilters({ ...draftFilters, alertId, agentId, ruleId: draftFilters.ruleId.trim(), sourceIp: draftFilters.sourceIp.trim() });
  }

  const statusDescription = source?.source_status === 'not_configured'
    ? 'Chưa cấu hình nguồn Wazuh. Không có kết nối hoặc dữ liệu cảnh báo trực tiếp.'
    : source?.source_status === 'configured_unverified'
      ? 'Đã cấu hình nhưng chưa xác minh kết nối Wazuh.'
      : source?.source_status === 'healthy'
        ? 'Lần đọc nguồn gần nhất đã thành công.'
        : source?.source_status === 'gap'
          ? 'Phát hiện khoảng trống trong nguồn; cần xử lý trước khi coi dữ liệu là đầy đủ.'
          : source?.source_status === 'stale'
            ? 'Không có quan sát nguồn mới trong ngưỡng cập nhật; dữ liệu có thể đã cũ.'
          : source?.source_status === 'degraded'
            ? 'Nguồn đang suy giảm; dữ liệu có thể cũ hoặc không đầy đủ.'
            : 'Trạng thái nguồn chưa xác định.';

  if (loading) return <div className="slice-loading" role="status">Đang tải cảnh báo từ PostgreSQL…</div>;
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">SECURITY EVENTS</p><h1>Security alerts</h1><p className="slice-muted">Cảnh báo đã lưu trong PostgreSQL. Danh sách trống không có nghĩa hệ thống an toàn.</p></div><span className="slice-count">{total} bản ghi</span></header>
    {error && <div className="slice-alert" role="alert">{error}<button className="slice-link" onClick={() => void load()}>Thử lại</button></div>}
    <section className="slice-stats" aria-label="Tình trạng cảnh báo">
      <article className="slice-stat"><span className="slice-stat-icon"><Bell size={18} aria-hidden="true" /></span><span className="slice-muted">Cảnh báo đã lưu</span><strong>{source?.alert_count ?? 0}</strong><small>{total} bản ghi khớp bộ lọc</small></article>
      <article className="slice-stat"><span className="slice-stat-icon"><ShieldAlert size={18} aria-hidden="true" /></span><span className="slice-muted">Tình trạng nguồn</span><strong>{source?.source_status ?? 'unknown'}</strong><small>{statusDescription}</small></article>
      <article className="slice-stat"><span className="slice-stat-icon"><Bell size={18} aria-hidden="true" /></span><span className="slice-muted">Sự kiện mới nhất</span><strong>{source?.last_alert_at ? new Date(source.last_alert_at).toLocaleDateString() : 'Chưa có'}</strong><small>{source?.last_alert_at ? new Date(source.last_alert_at).toLocaleTimeString() : 'Chưa ghi nhận alert'}</small></article>
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Alert records</h2><p>{statusDescription}</p></div><button className="slice-button" onClick={() => void load()}>Refresh</button></div>
      <form className="slice-form slice-alert-filters" aria-label="Lọc cảnh báo nâng cao" onSubmit={applyFilters}>
        <label className="slice-inline-field">Alert ID<input type="number" min={1} max={2147483647} inputMode="numeric" value={draftFilters.alertId} onChange={(event) => setDraftFilters((current) => ({ ...current, alertId: event.target.value }))} /></label>
        <label className="slice-inline-field">Severity<select value={draftFilters.severity} onChange={(event) => setDraftFilters((current) => ({ ...current, severity: event.target.value }))}><option value="">Tất cả mức độ</option>{['low', 'medium', 'high', 'critical', 'unknown'].map((value) => <option key={value} value={value}>{value}</option>)}</select></label>
        <label className="slice-inline-field">Event category<select value={draftFilters.eventCategory} onChange={(event) => setDraftFilters((current) => ({ ...current, eventCategory: event.target.value }))}><option value="">Tất cả loại sự kiện</option><option value="security_event">Security event</option><option value="system_status">System status</option><option value="unclassified">Unclassified</option></select></label>
        <label className="slice-inline-field">Agent ID<input type="number" min={1} max={2147483647} inputMode="numeric" value={draftFilters.agentId} onChange={(event) => setDraftFilters((current) => ({ ...current, agentId: event.target.value }))} /></label>
        <label className="slice-inline-field">Rule ID<input type="text" maxLength={80} value={draftFilters.ruleId} onChange={(event) => setDraftFilters((current) => ({ ...current, ruleId: event.target.value }))} /></label>
        <label className="slice-inline-field">IP nguồn<input type="text" maxLength={45} inputMode="text" value={draftFilters.sourceIp} onChange={(event) => setDraftFilters((current) => ({ ...current, sourceIp: event.target.value }))} /></label>
        <label className="slice-inline-field">Từ thời điểm<input type="datetime-local" value={draftFilters.fromAt} onChange={(event) => setDraftFilters((current) => ({ ...current, fromAt: event.target.value }))} /></label>
        <label className="slice-inline-field">Đến thời điểm<input type="datetime-local" value={draftFilters.toAt} onChange={(event) => setDraftFilters((current) => ({ ...current, toAt: event.target.value }))} /></label>
        <button className="slice-button" type="submit">Apply filters</button>
      </form>
      <div className="slice-row-actions" role="group" aria-label="Lọc cảnh báo">
        {[['all', 'Tất cả'], ['open', 'Mở'], ['acknowledged', 'Đã xác nhận'], ['false_positive', 'False positive']].map(([value, label]) => <button key={value} className="slice-button" aria-pressed={filter === value} onClick={() => { setPage(1); setFilter(value); }}>{label}</button>)}
      </div>
      {alerts.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Mức</th><th>Loại sự kiện</th><th>Sự kiện</th><th>Agent / IP nguồn</th><th>Rule</th><th>Thời điểm</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{alerts.map((alert) => <tr key={alert.id}><td>{alert.severity}{alert.rule_level === null ? '' : ` (${alert.rule_level})`}</td><td><span className="slice-status">{alert.event_category === 'system_status' ? 'System status' : alert.event_category === 'security_event' ? 'Security event' : 'Unclassified'}</span></td><td><strong>{alert.description}</strong><small className="slice-subline">Nguồn: {alert.manager_key} · Nhận lúc {new Date(alert.ingested_at).toLocaleString()}</small></td><td>{alert.agent_name || alert.agent_external_id || 'Unknown'}<small className="slice-subline">{alert.source_ip || 'Không có IP nguồn'}</small></td><td>{alert.rule_id}</td><td>{alert.event_at ? new Date(alert.event_at).toLocaleString() : 'Không có timestamp'}</td><td><span className={`slice-status ${alert.triage_status === 'open' ? 'is-disabled' : 'is-active'}`}>{alert.triage_status}</span></td><td><div className="slice-row-actions"><button className="slice-link" aria-label={`View details for alert ${alert.id}`} onClick={() => void showAlertDetails(alert.id)}>View details</button>{canTriage && alert.triage_status === 'open' ? <><button className="slice-link" disabled={busy === alert.id} onClick={() => void triage(alert.id, 'acknowledged')}>{busy === alert.id ? 'Đang lưu…' : 'Xác nhận'}</button><button className="slice-link danger" disabled={busy === alert.id} onClick={() => void triage(alert.id, 'false_positive')}>False positive</button></> : null}</div></td></tr>)}</tbody></table></div> : <p className="slice-state">{total === 0 ? 'Chưa có cảnh báo nào được nhập từ nguồn.' : 'Không có cảnh báo khớp bộ lọc.'}</p>}
      <div className="slice-row-actions" aria-label="Phân trang cảnh báo"><button className="slice-button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>Trang trước</button><span className="slice-muted">Trang {page}</span><button className="slice-button" disabled={page * 20 >= total} onClick={() => setPage((value) => value + 1)}>Trang sau</button></div>
    </section>
    <Dialog open={selectedAlertId !== null} title="Alert details" description={selectedAlertId ? `Safe details for alert #${selectedAlertId}; raw source payload is not exposed.` : undefined} onClose={closeAlertDetails}>
      {detailError ? <div className="slice-alert" role="alert">{detailError}</div> : !selectedAlert ? <div className="slice-state" role="status">Loading alert details…</div> : <dl className="slice-definition">
        <div><dt>Severity</dt><dd>{selectedAlert.severity}{selectedAlert.rule_level === null ? '' : ` (rule level ${selectedAlert.rule_level})`}</dd></div>
        <div><dt>Event</dt><dd>{selectedAlert.description}</dd></div>
        <div><dt>Event category</dt><dd>{selectedAlert.event_category === 'system_status' ? 'System status' : selectedAlert.event_category === 'security_event' ? 'Security event' : 'Unclassified'}</dd></div>
        <div><dt>Provider</dt><dd>{selectedAlert.manager_key}</dd></div>
        <div><dt>External event ID</dt><dd>{selectedAlert.external_id}</dd></div>
        <div><dt>Agent</dt><dd>{selectedAlert.agent_name || selectedAlert.agent_external_id || 'Unknown'}{selectedAlert.agent_id ? ` (#${selectedAlert.agent_id})` : ''}</dd></div>
        <div><dt>Rule</dt><dd>{selectedAlert.rule_id}</dd></div>
        <div><dt>Source IP</dt><dd>{selectedAlert.source_ip || 'Unknown'}</dd></div>
        <div><dt>Target IP</dt><dd>{selectedAlert.target_ip || 'Unknown'}</dd></div>
        <div><dt>Event time</dt><dd>{selectedAlert.event_at ? <time dateTime={selectedAlert.event_at}>{new Date(selectedAlert.event_at).toLocaleString()}</time> : 'Unknown'}</dd></div>
        <div><dt>Ingested</dt><dd><time dateTime={selectedAlert.ingested_at}>{new Date(selectedAlert.ingested_at).toLocaleString()}</time></dd></div>
        <div><dt>Triage</dt><dd>{selectedAlert.triage_status}</dd></div>
      </dl>}
      {canReadAudit && selectedAlert && <a className="slice-button" href={`/audit?entity_type=security_alert&entity_id=${selectedAlert.id}`}>View related audit events</a>}
      {canManageIncidents && selectedAlert && <a className="slice-button" href={`/incidents?alert_id=${selectedAlert.id}`}>Create incident from this alert</a>}
    </Dialog>
  </div>;
}

export default AlertsPage;

import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { parseAlertId, parseIncidentId } from './incidentFilters.js';

/** @typedef {{id:number,title:string,description:string|null,priority:string,status:string,assignee_id:number|null,assignee_name:string|null,creator_id:number|null,auto_alert_id:number|null,trigger_policy_id:number|null,resolution:string|null,resolved_at:string|null,closed_at:string|null,version:number,created_at:string,updated_at:string}} IncidentRecord */
/** @typedef {{items:IncidentRecord[],total:number,page:number,page_size:number}} IncidentPage */
/** @typedef {{id:number,title:string,priority:string,status:string,created_at:string,updated_at:string}} IncidentSummary */
/** @typedef {IncidentRecord|IncidentSummary} IncidentRow */
/** @typedef {{id:number,username:string,display_name:string,role:string}} Assignee */
/** @typedef {{id:number,actor_id:number|null,action:string,from_status:string|null,to_status:string|null,reason:string|null,created_at:string}} HistoryRecord */
/** @typedef {{id:number,user_id:number,username:string,body:string,created_at:string}} CommentRecord */
/** @typedef {IncidentRecord & {history:HistoryRecord[],comments:CommentRecord[],alert_ids:number[]}} IncidentDetail */

/** @param {string} value */
function displayUtcTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, { timeZone: 'UTC', timeZoneName: 'short' });
}

function IncidentsPage({ canManage = false, canReadAudit = false, locationSearch = window.location.search }) {
  const incidentFilter = parseIncidentId(new URLSearchParams(locationSearch).get('incident_id'));
  const alertFilter = parseAlertId(new URLSearchParams(locationSearch).get('alert_id'));
  const incidentFilterId = incidentFilter.kind === 'valid' ? incidentFilter.id : null;
  const [incidents, setIncidents] = useState(/** @type {IncidentRow[]} */ ([]));
  const [assignees, setAssignees] = useState(/** @type {Assignee[]} */ ([]));
  const [detail, setDetail] = useState(/** @type {IncidentDetail|null} */ (null));
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('unknown');
  const [createAlertId, setCreateAlertId] = useState(alertFilter.kind === 'valid' ? String(alertFilter.id) : '');
  const [editTitle, setEditTitle] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editPriority, setEditPriority] = useState('unknown');
  const [comment, setComment] = useState('');
  const [resolution, setResolution] = useState('');
  const [reason, setReason] = useState('');
  const [alertId, setAlertId] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    if (incidentFilter.kind === 'invalid') {
      setIncidents([]);
      setDetail(null);
      setError('Incident link is invalid. Open a notification with a valid incident ID.');
      setLoading(false);
      return;
    }
    try {
      const query = new URLSearchParams({ page: '1', page_size: '100' });
      if (incidentFilterId !== null) query.set('incident_id', String(incidentFilterId));
      const pageRequest = api(`/api/v1/incidents?${query.toString()}`, { signal });
      const [pageData, assigneeData] = canManage
        ? await Promise.all([pageRequest, api('/api/v1/incidents/assignees', { signal })])
        : [await pageRequest, []];
      if (signal?.aborted) return;
      const rows = /** @type {IncidentPage} */ (pageData).items;
      setIncidents(rows);
      setAssignees(/** @type {Assignee[]} */ (assigneeData));
      setError('');
      if (incidentFilterId !== null) {
        const matched = rows.some((row) => row.id === incidentFilterId);
        if (!matched) {
          setDetail(null);
          setError(`Incident #${incidentFilterId} was not found or is not available.`);
        } else if (canManage) {
          const selected = /** @type {IncidentDetail} */ (await api(`/api/v1/incidents/${incidentFilterId}`, { signal }));
          if (signal?.aborted) return;
          setDetail(selected);
          setEditTitle(selected.title);
          setEditDescription(selected.description || '');
          setEditPriority(selected.priority);
        }
      }
    } catch (cause) {
      if (!isAbortError(cause)) setError(errorMessage(cause, 'Incident list could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [canManage, incidentFilter.kind, incidentFilterId]);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {number} id */
  async function selectIncident(id) {
    setBusy('detail');
    try {
      const selected = /** @type {IncidentDetail} */ (await api(`/api/v1/incidents/${id}`));
      setDetail(selected);
      setEditTitle(selected.title);
      setEditDescription(selected.description || '');
      setEditPriority(selected.priority);
      setError('');
    } catch (cause) {
      setError(errorMessage(cause, 'Incident details could not be loaded.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function updateMetadata(event) {
    event.preventDefault();
    if (!detail || !editTitle.trim()) return;
    setBusy('metadata');
    setError('');
    try {
      await api(`/api/v1/incidents/${detail.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          title: editTitle.trim(),
          description: editDescription.trim() || null,
          priority: editPriority,
        }),
      });
      await load();
      await selectIncident(detail.id);
    } catch (cause) {
      setError(errorMessage(cause, 'Incident details could not be saved.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function create(event) {
    event.preventDefault();
    if (!title.trim()) return;
    const normalizedAlertId = createAlertId.trim();
    const parsedAlertId = parseAlertId(normalizedAlertId);
    if (normalizedAlertId && parsedAlertId.kind !== 'valid') {
      setError('Alert ID phải là số nguyên dương hợp lệ.');
      return;
    }
    setBusy('create');
    setError('');
    try {
      const created = /** @type {IncidentRecord} */ (await api('/api/v1/incidents', {
        method: 'POST',
        body: JSON.stringify({
          title: title.trim(),
          description: description.trim() || null,
          priority,
          ...(parsedAlertId.kind === 'valid' ? { alert_id: parsedAlertId.id } : {}),
        }),
      }));
      setTitle('');
      setDescription('');
      setCreateAlertId('');
      await load();
      await selectIncident(created.id);
    } catch (cause) {
      setError(errorMessage(cause, 'Incident could not be created.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {IncidentDetail} current @param {string} target */
  async function transition(current, target) {
    if (target === 'closed' && !window.confirm('Đóng incident này? Hành động sẽ được lưu vào lịch sử audit.')) return;
    if (target === 'open' && !reason.trim()) {
      setError('Nhập lý do trước khi mở lại incident.');
      return;
    }
    if (target === 'resolved' && !resolution.trim()) {
      setError('Nhập kết quả xử lý trước khi chuyển sang resolved.');
      return;
    }
    setBusy('transition');
    setError('');
    try {
      await api(`/api/v1/incidents/${current.id}/transition`, {
        method: 'POST',
        body: JSON.stringify({ to_status: target, resolution: resolution.trim() || null, reason: reason.trim() || null }),
      });
      await load();
      await selectIncident(current.id);
      setResolution('');
      setReason('');
    } catch (cause) {
      setError(errorMessage(cause, 'Incident transition was rejected.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {import('react').ChangeEvent<HTMLSelectElement>} event */
  async function assign(event) {
    if (!detail) return;
    const value = /** @type {HTMLSelectElement} */ (event.currentTarget).value;
    setBusy('assignment');
    setError('');
    try {
      await api(`/api/v1/incidents/${detail.id}/assignment`, {
        method: 'PATCH',
        body: JSON.stringify({ assignee_id: value ? Number(value) : null }),
      });
      await load();
      await selectIncident(detail.id);
    } catch (cause) {
      setError(errorMessage(cause, 'Incident assignment could not be saved.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function addComment(event) {
    event.preventDefault();
    if (!detail || !comment.trim()) return;
    setBusy('comment');
    setError('');
    try {
      await api(`/api/v1/incidents/${detail.id}/comments`, { method: 'POST', body: JSON.stringify({ body: comment.trim() }) });
      setComment('');
      await selectIncident(detail.id);
    } catch (cause) {
      setError(errorMessage(cause, 'Comment could not be added.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function linkAlert(event) {
    event.preventDefault();
    if (!detail || !/^\d+$/.test(alertId) || Number(alertId) < 1) {
      setError('Nhập alert ID hợp lệ.');
      return;
    }
    setBusy('link');
    setError('');
    try {
      await api(`/api/v1/incidents/${detail.id}/alerts`, { method: 'POST', body: JSON.stringify({ alert_id: Number(alertId) }) });
      setAlertId('');
      await selectIncident(detail.id);
    } catch (cause) {
      setError(errorMessage(cause, 'Alert could not be linked.'));
    } finally {
      setBusy('');
    }
  }

  if (loading) return <div className="slice-loading" role="status">Đang tải incidents từ PostgreSQL…</div>;
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">{canManage ? 'ANALYST WORKFLOW' : 'SECURITY SUMMARY'}</p><h1>Incidents</h1><p className="slice-muted">{canManage ? 'Incident và lịch sử được lưu bền vững; thao tác có phân quyền và ghi audit.' : 'Tóm tắt incident đã được giới hạn theo quyền xem; chi tiết và bằng chứng yêu cầu quyền analyst.'}</p></div><span className="slice-count">{incidents.length} incident</span></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {incidentFilterId !== null && <p className="slice-muted" role="status">Showing incident #{incidentFilterId} from its notification.</p>}
    {canManage && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Tạo incident</h2><p>Dữ liệu được lưu vào PostgreSQL, không dùng fixture ở giao diện.</p></div></div>
      <form className="slice-form" onSubmit={(event) => void create(event)}>
        <label>Tiêu đề<input required maxLength={255} value={title} onChange={(event) => setTitle(event.target.value)} /></label>
        <label>Ưu tiên<select value={priority} onChange={(event) => setPriority(event.target.value)}><option value="unknown">Unknown</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label>
        <label>Alert ID liên quan (không bắt buộc)<input inputMode="numeric" maxLength={10} value={createAlertId} onChange={(event) => setCreateAlertId(event.target.value)} /></label>
        <label>Mô tả<textarea maxLength={8000} value={description} onChange={(event) => setDescription(event.target.value)} rows={3} /></label>
        <button className="slice-primary" disabled={busy === 'create'}>{busy === 'create' ? 'Đang tạo…' : 'Tạo incident'}</button>
      </form>
    </section>}
    <div className="slice-security-grid">
      <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Danh sách incidents</h2><p>Chọn một dòng để xem lịch sử và thao tác.</p></div><button className="slice-button" onClick={() => void load()}>Refresh</button></div>
        {incidents.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Incident</th><th>Priority</th><th>Status</th>{canManage ? <th>Assignee</th> : <th>Updated</th>}</tr></thead><tbody>{incidents.map((incident) => <tr key={incident.id}><td>{canManage ? <button className="slice-link" aria-current={detail?.id === incident.id ? 'true' : undefined} disabled={busy === 'detail'} onClick={() => void selectIncident(incident.id)}>{incident.title}</button> : incident.title}<small className="slice-subline">#{incident.id}</small></td><td>{incident.priority}</td><td><span className="slice-status is-disabled">{incident.status}</span></td><td>{canManage ? (('assignee_name' in incident && incident.assignee_name) || 'Unassigned') : new Date(incident.updated_at).toLocaleString()}</td></tr>)}</tbody></table></div> : <p className="slice-state">{incidentFilterId !== null ? 'Không tìm thấy incident được liên kết.' : 'Chưa có incident.'}</p>}
      </section>
      {canManage && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Chi tiết</h2><p>{detail ? `Incident #${detail.id} · version ${detail.version}` : 'Chưa chọn incident'}</p></div></div>
        {!detail ? <p className="slice-state">Chọn incident trong danh sách.</p> : <>
          <form className="slice-form" onSubmit={(event) => void updateMetadata(event)}>
            <label>Tiêu đề<input required maxLength={255} value={editTitle} onChange={(event) => setEditTitle(event.target.value)} /></label>
            <label>Ưu tiên<select value={editPriority} onChange={(event) => setEditPriority(event.target.value)}><option value="unknown">Unknown</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label>
            <label>Mô tả<textarea maxLength={8000} value={editDescription} onChange={(event) => setEditDescription(event.target.value)} rows={2} /></label>
            <button className="slice-button" disabled={Boolean(busy) || !editTitle.trim()}>{busy === 'metadata' ? 'Đang lưu…' : 'Lưu chi tiết'}</button>
          </form>
          <dl className="slice-definition"><div><dt>Trạng thái</dt><dd>{detail.status}</dd></div><div><dt>Người giao</dt><dd>{detail.assignee_name || 'Chưa giao'}</dd></div><div><dt>Alert liên kết</dt><dd>{detail.alert_ids.length ? detail.alert_ids.map((id) => <a key={id} href={`/alerts?alert_id=${id}`}>Alert #{id}</a>) : 'Không có'}</dd></div><div><dt>Mô tả</dt><dd>{detail.description || 'Không có mô tả'}</dd></div></dl>
          {canReadAudit && <p><a className="slice-link" href={`/audit?entity_type=incident&entity_id=${detail.id}`}>View related audit events</a></p>}
          <label className="slice-inline-field">Giao cho<select value={detail.assignee_id ?? ''} disabled={busy === 'assignment'} onChange={(event) => void assign(event)}><option value="">Chưa giao</option>{assignees.map((person) => <option key={person.id} value={person.id}>{person.display_name} ({person.role})</option>)}</select></label>
          {detail.status === 'open' && <button className="slice-button" disabled={Boolean(busy)} onClick={() => void transition(detail, 'investigating')}>Bắt đầu điều tra</button>}
          {detail.status === 'investigating' && <><label className="slice-inline-field">Kết quả xử lý<textarea maxLength={2000} value={resolution} onChange={(event) => setResolution(event.target.value)} rows={2} /></label><button className="slice-button" disabled={Boolean(busy)} onClick={() => void transition(detail, 'resolved')}>Resolve</button></>}
          {detail.status === 'resolved' && <button className="slice-button" disabled={Boolean(busy)} onClick={() => void transition(detail, 'closed')}>Close</button>}
          {(detail.status === 'resolved' || detail.status === 'closed') && <><label className="slice-inline-field">Lý do mở lại<textarea maxLength={2000} value={reason} onChange={(event) => setReason(event.target.value)} rows={2} /></label><button className="slice-button" disabled={Boolean(busy)} onClick={() => void transition(detail, 'open')}>Mở lại</button></>}
          <form className="slice-inline-form" onSubmit={(event) => void linkAlert(event)}><label>Alert ID<input inputMode="numeric" value={alertId} onChange={(event) => setAlertId(event.target.value)} /></label><button className="slice-button" disabled={Boolean(busy)}>Liên kết alert</button></form>
          <form className="slice-inline-form" onSubmit={(event) => void addComment(event)}><label>Ghi chú analyst<textarea maxLength={4000} value={comment} onChange={(event) => setComment(event.target.value)} rows={2} /></label><button className="slice-button" disabled={Boolean(busy) || !comment.trim()}>Thêm ghi chú</button></form>
          <h3>Lịch sử</h3><ol className="slice-history">{detail.history.map((entry) => <li key={entry.id}><strong>{entry.action}</strong><span>{entry.from_status || '—'} → {entry.to_status || '—'}</span><span>Actor {entry.actor_id ? `#${entry.actor_id}` : 'System'}</span><time dateTime={entry.created_at}>{displayUtcTime(entry.created_at)}</time>{entry.reason && <p>{entry.reason}</p>}</li>)}</ol>
          <h3>Ghi chú</h3>{detail.comments.length ? detail.comments.map((entry) => <article className="slice-comment" key={entry.id}><strong>{entry.username}</strong><time>{new Date(entry.created_at).toLocaleString()}</time><p>{entry.body}</p></article>) : <p className="slice-state">Chưa có ghi chú.</p>}
        </>}
      </section>}
    </div>
  </div>;
}

export default IncidentsPage;

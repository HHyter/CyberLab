import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';

/** @typedef {{id:number,name:string,description:string|null,min_rule_level:number,enabled:boolean,auto_incident:boolean,created_by:number|null,updated_by:number|null,created_at:string,updated_at:string}} PolicyRecord */
/** @typedef {{items:PolicyRecord[],total:number,page:number,page_size:number}} PolicyPage */
/** @typedef {{description:string,min_rule_level:string,enabled:boolean,auto_incident:boolean}} PolicyEdit */

function PoliciesPage() {
  const [policies, setPolicies] = useState(/** @type {PolicyRecord[]} */ ([]));
  const [edits, setEdits] = useState(/** @type {Record<number,PolicyEdit>} */ ({}));
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [minLevel, setMinLevel] = useState('8');
  const [autoIncident, setAutoIncident] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const result = /** @type {PolicyPage} */ (await api('/api/v1/policies?page=1&page_size=100', { signal }));
      if (signal?.aborted) return;
      setPolicies(result.items);
      setEdits(Object.fromEntries(result.items.map((policy) => [policy.id, {
        description: policy.description || '',
        min_rule_level: String(policy.min_rule_level),
        enabled: policy.enabled,
        auto_incident: policy.auto_incident,
      }])));
      setError('');
    } catch (cause) {
      if (!isAbortError(cause)) setError(errorMessage(cause, 'Security policies could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function create(event) {
    event.preventDefault();
    if (!name.trim()) return;
    const parsedLevel = Number(minLevel);
    if (!Number.isInteger(parsedLevel) || parsedLevel < 0 || parsedLevel > 15) {
      setError('Rule level phải là số nguyên từ 0 đến 15.');
      return;
    }
    setBusy('create');
    setError('');
    try {
      await api('/api/v1/policies', {
        method: 'POST',
        body: JSON.stringify({ name: name.trim(), description: description.trim() || null, min_rule_level: parsedLevel, auto_incident: autoIncident }),
      });
      setName('');
      setDescription('');
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'Policy could not be created.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {PolicyRecord} policy */
  async function save(policy) {
    const draft = edits[policy.id];
    const parsedLevel = Number(draft.min_rule_level);
    if (!Number.isInteger(parsedLevel) || parsedLevel < 0 || parsedLevel > 15) {
      setError('Rule level phải là số nguyên từ 0 đến 15.');
      return;
    }
    if (policy.enabled && !draft.enabled && !window.confirm('Tắt policy này? Các cảnh báo mới sẽ không tạo incident theo policy này.')) return;
    setBusy(`save-${policy.id}`);
    setError('');
    try {
      await api(`/api/v1/policies/${policy.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ description: draft.description.trim() || null, min_rule_level: parsedLevel, enabled: draft.enabled, auto_incident: draft.auto_incident }),
      });
      await load();
    } catch (cause) {
      setError(errorMessage(cause, 'Policy changes could not be saved.'));
    } finally {
      setBusy('');
    }
  }

  if (loading) return <div className="slice-loading" role="status">Đang tải policies từ PostgreSQL…</div>;
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">DETECTION RULES</p><h1>Security policies</h1><p className="slice-muted">Policy chỉ dùng rule level và trạng thái rõ ràng; dữ liệu chưa xác minh không tự tạo incident.</p></div><span className="slice-count">{policies.length} policy</span></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Tạo policy</h2><p>Rule level 16 hoặc không xác định không kích hoạt incident tự động.</p></div></div>
      <form className="slice-form" onSubmit={(event) => void create(event)}>
        <label>Tên<input required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} /></label>
        <label>Rule level tối thiểu<input type="number" min="0" max="15" step="1" required value={minLevel} onChange={(event) => setMinLevel(event.target.value)} /></label>
        <label>Mô tả<textarea maxLength={1000} value={description} onChange={(event) => setDescription(event.target.value)} rows={2} /></label>
        <label className="slice-checkbox"><input type="checkbox" checked={autoIncident} onChange={(event) => setAutoIncident(event.target.checked)} /> Tự tạo incident khi khớp</label>
        <button className="slice-primary" disabled={busy === 'create'}>{busy === 'create' ? 'Đang lưu…' : 'Tạo policy'}</button>
      </form>
    </section>
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Policies đã lưu</h2><p>Vô hiệu hóa policy để lưu lại lịch sử; không xóa policy đang được incident tham chiếu.</p></div><button className="slice-button" onClick={() => void load()}>Refresh</button></div>
      {policies.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Policy</th><th>Rule level</th><th>Trạng thái</th><th>Tạo incident</th><th>Thao tác</th></tr></thead><tbody>{policies.map((policy) => {
        const draft = edits[policy.id];
        if (!draft) return null;
        return <tr key={policy.id}><td><strong>{policy.name}</strong><label className="slice-policy-description">Mô tả<input maxLength={1000} aria-label={`Description for ${policy.name}`} value={draft.description} onChange={(event) => setEdits((current) => ({ ...current, [policy.id]: { ...draft, description: event.target.value } }))} /></label></td><td><input className="slice-compact-input" aria-label={`Minimum rule level for ${policy.name}`} type="number" min="0" max="15" step="1" value={draft.min_rule_level} onChange={(event) => setEdits((current) => ({ ...current, [policy.id]: { ...draft, min_rule_level: event.target.value } }))} /></td><td><label className="slice-checkbox"><input type="checkbox" checked={draft.enabled} onChange={(event) => setEdits((current) => ({ ...current, [policy.id]: { ...draft, enabled: event.target.checked } }))} /> {draft.enabled ? 'Enabled' : 'Disabled'}</label></td><td><label className="slice-checkbox"><input type="checkbox" checked={draft.auto_incident} onChange={(event) => setEdits((current) => ({ ...current, [policy.id]: { ...draft, auto_incident: event.target.checked } }))} /> Auto incident</label></td><td><button className="slice-link" disabled={busy === `save-${policy.id}`} onClick={() => void save(policy)}>{busy === `save-${policy.id}` ? 'Saving…' : 'Save changes'}</button></td></tr>;
      })}</tbody></table></div> : <p className="slice-state">Chưa có policy.</p>}
    </section>
  </div>;
}

export default PoliciesPage;

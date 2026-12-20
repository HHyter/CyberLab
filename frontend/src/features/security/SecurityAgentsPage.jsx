import { useCallback, useEffect, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';

/** @typedef {{id:number,manager_key:string,external_id:string,name:string,status:string,asset_id:number|null,asset_name:string|null,last_seen_at:string|null,observed_at:string,manager_version:string|null}} AgentRecord */
/** @typedef {{items:AgentRecord[],total:number,page:number,page_size:number}} AgentPage */
/** @typedef {{id:number,name:string,archived_at:string|null}} AssetOption */
/** @typedef {{items:AssetOption[],total:number,page:number,page_size:number}} AssetPage */
/** @typedef {{source_status:string,configuration_status:string,agent_count:number,last_observed_at:string|null,error_code:string|null}} SourceStatus */

/** @param {{canManage:boolean}} props */
function SecurityAgentsPage({ canManage }) {
  const [agents, setAgents] = useState(/** @type {AgentRecord[]} */ ([]));
  const [assets, setAssets] = useState(/** @type {AssetOption[]} */ ([]));
  const [status, setStatus] = useState(/** @type {SourceStatus|null} */ (null));
  const [mappings, setMappings] = useState(/** @type {Record<number,string>} */ ({}));
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const [agentPage, sourceStatus, assetPage] = await Promise.all([
        api('/api/v1/security/agents?page=1&page_size=100', { signal }),
        api('/api/v1/security/status', { signal }),
        canManage ? api('/api/v1/inventory/assets?page=1&page_size=100', { signal }) : Promise.resolve(null),
      ]);
      if (signal?.aborted) return;
      const pageData = /** @type {AgentPage} */ (agentPage);
      setAgents(pageData.items);
      setAssets(assetPage ? /** @type {AssetPage} */ (assetPage).items : []);
      setStatus(/** @type {SourceStatus} */ (sourceStatus));
      setMappings(Object.fromEntries(pageData.items.map((agent) => [agent.id, agent.asset_id ? String(agent.asset_id) : ''])));
      setError('');
    } catch (reason) {
      if (!isAbortError(reason)) setError(errorMessage(reason, 'Agent inventory could not be loaded.'));
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [canManage]);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  async function refreshFromManager() {
    setBusy('sync');
    setError('');
    try {
      await api('/api/v1/security/agents/sync', { method: 'POST' });
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The Wazuh Manager API could not be verified.'));
    } finally {
      setBusy('');
    }
  }

  /** @param {AgentRecord} agent */
  async function saveMapping(agent) {
    const value = mappings[agent.id]?.trim() || '';
    if (value && (!/^\d+$/.test(value) || Number(value) < 1)) {
      setError('Asset ID phải là số nguyên dương; để trống nếu chưa liên kết.');
      return;
    }
    setBusy(`map-${agent.id}`);
    setError('');
    try {
      await api(`/api/v1/security/agents/${agent.id}/asset`, {
        method: 'PATCH',
        body: JSON.stringify({ asset_id: value ? Number(value) : null }),
      });
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The asset mapping could not be saved.'));
    } finally {
      setBusy('');
    }
  }

  if (loading) return <div className="slice-loading" role="status">Đang tải agent từ PostgreSQL…</div>;
  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">WAZUH INTEGRATION</p><h1>Security agents</h1><p className="slice-muted">Trạng thái chỉ phản ánh quan sát nhận được; không suy diễn agent đang hoạt động khi nguồn chưa được xác minh.</p></div><span className="slice-count">{status?.agent_count ?? 0} agent</span></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Manager connection</h2><p>Configuration: {status?.configuration_status ?? 'unknown'} · Source: {status?.source_status ?? 'unknown'}{status?.last_observed_at ? ` · Observed ${new Date(status.last_observed_at).toLocaleString()}` : ''}</p></div><div className="slice-row-actions"><button className="slice-button" onClick={() => void load()}>Reload</button>{canManage && <button className="slice-primary" disabled={busy === 'sync'} onClick={() => void refreshFromManager()}>{busy === 'sync' ? 'Verifying…' : 'Sync from Wazuh'}</button>}</div></div>
      {status?.source_status === 'not_configured' && <p className="slice-state">Wazuh chưa được cấu hình. Danh sách dưới đây không có dữ liệu live.</p>}
      {agents.length ? <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Agent</th><th>State</th><th>Version</th><th>Last seen</th><th>Asset</th><th>Action</th></tr></thead><tbody>{agents.map((agent) => <tr key={agent.id}><td><strong>{agent.name}</strong><small className="slice-subline">{agent.external_id}</small></td><td><span className={`slice-status ${agent.status === 'active' ? 'is-active' : 'is-disabled'}`}>{agent.status}</span></td><td>{agent.manager_version || 'Unknown'}</td><td>{agent.last_seen_at ? new Date(agent.last_seen_at).toLocaleString() : 'Not reported'}</td><td>{agent.asset_name || 'Unlinked'}{canManage && <label className="slice-agent-map">Linked asset<select aria-label={`Asset mapping for ${agent.name}`} value={mappings[agent.id] ?? ''} onChange={(event) => setMappings((current) => ({ ...current, [agent.id]: event.target.value }))}><option value="">Unlinked</option>{agent.asset_id && !assets.some((asset) => asset.id === agent.asset_id) && <option value={agent.asset_id} disabled>Asset #{agent.asset_id} is unavailable</option>}{assets.map((asset) => <option key={asset.id} value={asset.id}>{asset.name} (#{asset.id})</option>)}</select></label>}</td><td>{canManage ? <button className="slice-link" disabled={busy === `map-${agent.id}`} onClick={() => void saveMapping(agent)}>{busy === `map-${agent.id}` ? 'Saving…' : 'Save mapping'}</button> : '—'}</td></tr>)}</tbody></table></div> : <p className="slice-state">Chưa có agent đã đồng bộ. Không tạo agent giả để lấp danh sách.</p>}
    </section>
  </div>;
}

export default SecurityAgentsPage;

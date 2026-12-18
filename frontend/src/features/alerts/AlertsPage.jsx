import { useState } from 'react';
import {
  Activity, AlertTriangle, ArrowUpRight, Bell, Check, CircleHelp, Clock3, Cpu,
  FileClock, LoaderCircle, LockKeyhole, Network, Play, Server, Shield,
  ShieldCheck, Square,
} from 'lucide-react';
import {
  AlertRow, EmptyState, MetricCard, PanelHeader, ResourceGauge,
  TerminalIcon, VmRow,
} from '../../components/ui.jsx';
import { formatDate } from '../../utils/format.js';
/** @typedef {import('../../types').LegacyAlertRecord} LegacyAlertRecord */

/** @param {{alerts: LegacyAlertRecord[], busy: string, onAcknowledge: (id: number | string) => Promise<void>}} props */
function AlertsPage({ alerts, busy, onAcknowledge }) {
  const [filter, setFilter] = useState('all');
  const visible = alerts.filter((item) => filter === 'all' || item.status === filter);
  const open = alerts.filter((item) => item.status === 'open').length;
  return <>
    <div className="metric-grid alert-metrics"><MetricCard title="Tất cả sự kiện" value={alerts.length} sub="Lưu gần nhất 300 sự kiện" icon={Bell} color="blue" detail="Event stream" /><MetricCard title="Chưa xác nhận" value={open} sub="Cần operator xem xét" icon={AlertTriangle} color={open ? 'red' : 'green'} detail="Trạng thái mở" /><MetricCard title="Mức cao (10–15)" value={alerts.filter((item) => item.level >= 10).length} sub="Theo severity của nguồn" icon={Shield} color="amber" detail="Mức cảnh báo" /><MetricCard title="Nguồn Wazuh" value={alerts.filter((item) => item.source === 'Wazuh').length} sub="Đã nhận qua API ingest" icon={ShieldCheck} color="violet" detail="Tích hợp tùy chọn" /></div>
    <section className="panel alerts-table-panel"><div className="alerts-toolbar"><div className="filter-chips"><button onClick={() => setFilter('all')} className={`filter-chip ${filter === 'all' ? 'selected' : ''}`}>Tất cả <b>{alerts.length}</b></button><button onClick={() => setFilter('open')} className={`filter-chip ${filter === 'open' ? 'selected' : ''}`}>Chưa xác nhận <b>{open}</b></button><button onClick={() => setFilter('acknowledged')} className={`filter-chip ${filter === 'acknowledged' ? 'selected' : ''}`}>Đã tiếp nhận</button></div><span className="toolbar-hint">Sự kiện được đọc từ PostgreSQL</span></div>
      <div className="alerts-table-head"><span>MỨC</span><span>SỰ KIỆN</span><span>AGENT / IP NGUỒN</span><span>THỜI GIAN</span><span>TRẠNG THÁI</span></div>
      {visible.map((alert) => <AlertRow key={alert.id} alert={alert} busy={busy} onAcknowledge={onAcknowledge} />)}
      {!visible.length && <EmptyState text="Không có cảnh báo phù hợp." />}
    </section>
    <div className="inline-info"><ShieldCheck size={16} /><span>API ingest Wazuh: <code>POST /api/alerts/ingest</code> với Bearer token. Cấu hình <code>CYBERLAB_INGEST_TOKEN</code> trước khi kết nối nguồn thật.</span></div>
  </>;
}

export default AlertsPage;

import {
  Activity, AlertTriangle, ArrowUpRight, Check, CircleHelp, Clock3, Cpu,
  FileClock, LoaderCircle, LockKeyhole, Network, Play, Server, Shield,
  ShieldCheck, Square,
} from 'lucide-react';
import {
  AlertRow, EmptyState, MetricCard, PanelHeader, ResourceGauge,
  TerminalIcon, VmRow,
} from '../../components/ui.jsx';
import { formatDate } from '../../utils/format.js';
function AuditPage({ logs }) {
  return <section className="panel audit-panel"><div className="audit-toolbar"><div><h2>Lịch sử thao tác</h2><p>Ghi lại hành động từ API và sự kiện được tiếp nhận.</p></div><span className="audit-retention">Tối đa 300 bản ghi gần nhất</span></div><div className="audit-table-head"><span>THỜI GIAN</span><span>NGƯỜI THỰC HIỆN</span><span>HÀNH ĐỘNG</span><span>ĐỐI TƯỢNG</span><span>CHI TIẾT</span></div>{logs.map((log) => <div className="audit-row" key={log.id}><span className="audit-time">{formatDate(log.created_at)}</span><span className="audit-actor"><span className="actor-avatar">{log.actor === 'wazuh' ? <ShieldCheck size={14} /> : <LockKeyhole size={14} />}</span>{log.actor}</span><span className="audit-action">{log.action}</span><strong className="audit-target">{log.target}</strong><span className="audit-detail">{log.detail}</span></div>)}{!logs.length && <EmptyState text="Chưa có nhật ký." />}</section>;
}

export default AuditPage;

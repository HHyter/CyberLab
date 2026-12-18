import {
  Activity, ArrowUpRight, Check, Cpu, FileClock, LoaderCircle, Play,
  Server, Square,
} from 'lucide-react';
import { formatDate, stateLabel } from '../utils/format.js';
/** @typedef {import('../types').LegacyVMRecord} LegacyVMRecord */
/** @typedef {import('../types').LegacyAlertRecord} LegacyAlertRecord */

/** @param {{title: string, value: string | number, sub: string, icon: import('lucide-react').LucideIcon, color: string, detail: string}} props */
function MetricCard({ title, value, sub, icon: Icon, color, detail }) {
  return <section className="metric-card"><div className={`metric-icon ${color}`}><Icon size={19} /></div><span className="metric-detail">{detail}</span><div className="metric-title">{title}</div><div className="metric-value">{value}</div><div className="metric-sub">{sub}</div></section>;
}

/** @param {{ title: string, subtitle: string, action?: string, onAction?: () => void }} props */
function PanelHeader({ title, subtitle, action, onAction }) {
  return <div className="panel-header"><div><h2>{title}</h2><p>{subtitle}</p></div>{action && <button className="text-action" onClick={onAction}>{action}<ArrowUpRight size={14} /></button>}</div>;
}

/** @param {{ vm: LegacyVMRecord, compact?: boolean, busy?: boolean | string | number, onAction?: (vm: LegacyVMRecord, action: string) => void, readOnly?: boolean }} props */
function VmRow({ vm, compact = false, busy, onAction, readOnly = false }) {
  const running = ['running', 'poweron'].includes((vm.state || '').toLowerCase());
  return <div className={`vm-row ${compact ? 'vm-row-compact' : ''}`}>
    <div className={`vm-avatar ${vm.hypervisor?.toLowerCase() === 'vmware' ? 'vmware' : ''}`}><Server size={18} /></div>
    <div className="vm-identity"><strong>{vm.name}</strong><span>{vm.os} <i>·</i> {vm.role}{vm.ip_address && <i> · {vm.ip_address}</i>}</span></div>
    <span className={`hypervisor-tag ${vm.hypervisor?.toLowerCase() === 'vmware' ? 'vmware-tag' : ''}`}>{vm.hypervisor}</span>
    <span className={`state-pill ${running ? 'state-running' : 'state-stopped'}`}><span />{stateLabel(vm.state)}</span>
    {!compact && <div className="vm-specs"><span><Cpu size={14} />{vm.cpu} vCPU</span><span><Activity size={14} />{vm.memory_gb} GB</span></div>}
    {!compact && onAction && <div className="vm-actions">
      {running ? <button className="action-button stop-action" disabled={Boolean(busy)} onClick={() => onAction(vm, 'shutdown')}><Square size={13} />Tắt mềm</button> : <button className="action-button start-action" disabled={Boolean(busy)} onClick={() => onAction(vm, 'start')}><Play size={13} />Khởi động</button>}
      {busy === vm.id && <LoaderCircle className="spin action-spinner" size={16} />}
    </div>}
    {!compact && readOnly && <div className="vm-actions"><span className="slice-muted">Planned for M05</span></div>}
  </div>;
}

/** @param {{label: string, value: number | null | undefined, color: string, suffix?: string}} props */
function ResourceGauge({ label, value, color, suffix = '%' }) {
  const safe = typeof value === 'number' ? Math.min(100, Math.max(0, value)) : 0;
  const gaugeStyle = /** @type {import('react').CSSProperties & { '--gauge-value': string }} */ ({ '--gauge-value': `${safe}%` });
  return <div className="gauge-wrap"><div className={`gauge ${color}`} style={gaugeStyle}><div className="gauge-center"><strong>{value == null ? '—' : `${value}${suffix}`}</strong><span>{label}</span></div></div></div>;
}

/** @param {{alert: LegacyAlertRecord, compact?: boolean, busy?: boolean | string, onAcknowledge?: (id: number | string) => void}} props */
function AlertRow({ alert, compact = false, busy, onAcknowledge }) {
  const severity = alert.level >= 10 ? 'critical' : alert.level >= 7 ? 'medium' : 'low';
  return <div className={`alert-row ${compact ? 'alert-row-compact' : ''}`}>
    <span className={`severity-pill ${severity}`}>L{alert.level}</span>
    <div className="alert-description"><strong>{alert.description}</strong><span>{alert.source === 'Demo' ? 'Dữ liệu minh họa' : `${alert.source || 'Wazuh'} · Rule ${alert.rule_id}`}</span></div>
    <div className="alert-source"><strong>{alert.agent}</strong><span>{alert.source_ip || 'Không có IP nguồn'}</span></div>
    <span className="alert-time">{formatDate(alert.created_at)}</span>
    <div className="alert-status-cell">{alert.status === 'open' ? <><span className="open-badge"><i />Chưa xác nhận</span>{!compact && onAcknowledge && <button className="ack-button" disabled={busy === `alert-${alert.id}`} onClick={() => onAcknowledge(alert.id)}>{busy === `alert-${alert.id}` ? <LoaderCircle className="spin" size={14} /> : <Check size={14} />}Tiếp nhận</button>}</> : <span className="acknowledged-badge"><Check size={13} />Đã tiếp nhận</span>}</div>
  </div>;
}

/** @param {{text: string}} props */
function EmptyState({ text }) {
  return <div className="empty-state"><div><FileClock size={20} /></div><span>{text}</span></div>;
}

function TerminalIcon() {
  return <span className="terminal-glyph">&gt;_</span>;
}

export { MetricCard, PanelHeader, VmRow, ResourceGauge, AlertRow, EmptyState, TerminalIcon };

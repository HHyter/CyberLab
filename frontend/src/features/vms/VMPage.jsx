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
function VMPage({ vms, mode, busy, onAction }) {
  const hypervisors = [...new Set(vms.map((vm) => vm.hypervisor))];
  return <>
    <div className="section-toolbar"><div className="filter-chips"><button className="filter-chip selected">Tất cả <b>{vms.length}</b></button>{hypervisors.map((name) => <button className="filter-chip" key={name}>{name} <b>{vms.filter((vm) => vm.hypervisor === name).length}</b></button>)}</div><span className="toolbar-hint"><Server size={14} /> Inventory {mode === 'live' ? 'đã đồng bộ' : 'mẫu'}</span></div>
    <section className="panel vm-table-panel"><div className="vm-table-head"><span>MÁY ẢO</span><span>HYPERVISOR</span><span>TRẠNG THÁI</span><span>CẤU HÌNH</span><span>THAO TÁC</span></div>{vms.map((vm) => <VmRow key={vm.id} vm={vm} busy={busy} onAction={onAction} />)}{!vms.length && <EmptyState text="Chưa có máy ảo trong config/inventory.json." />}</section>
    <div className="inline-info"><ShieldCheck size={16} /><span>Tắt máy dùng yêu cầu ACPI/soft shutdown. Hãy lưu công việc trong VM trước khi thao tác.</span></div>
  </>;
}

export default VMPage;

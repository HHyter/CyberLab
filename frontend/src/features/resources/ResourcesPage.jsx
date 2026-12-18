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
/** @param {{resources: import('../../types').HostResourceRecord, vms: import('../../types').LegacyVMRecord[]}} props */
function ResourcesPage({ resources, vms }) {
  return <>
    <div className="metric-grid resource-metrics">
      <MetricCard title="CPU Host" value={resources.cpu_percent == null ? '—' : `${resources.cpu_percent}%`} sub="Tổng CPU Windows" icon={Cpu} color="blue" detail="Theo thời gian thực" />
      <MetricCard title="RAM Host" value={resources.memory_percent == null ? '—' : `${resources.memory_percent}%`} sub={resources.memory_used_gb == null ? 'Chưa có dữ liệu' : `${resources.memory_used_gb} / ${resources.memory_total_gb} GB`} icon={Activity} color="violet" detail="Bộ nhớ vật lý" />
      <MetricCard title="VM đã khai báo" value={vms.length} sub={`${new Set(vms.map((vm) => vm.hypervisor)).size} nền tảng hypervisor`} icon={Server} color="green" detail="PostgreSQL inventory" />
      <MetricCard title="CPU ảo đã cấp" value={vms.reduce((n, vm) => n + (vm.cpu || 0), 0)} sub="vCPU trong inventory" icon={Activity} color="amber" detail="Tổng cấu hình" />
    </div>
    <div className="dashboard-grid resources-grid">
      <section className="panel resource-detail-panel"><PanelHeader title="Windows Host" subtitle="Mức sử dụng hiện tại" /><div className="resource-detail-body"><ResourceGauge label="CPU" value={resources.cpu_percent} color="blue" /><ResourceGauge label="RAM" value={resources.memory_percent} color="violet" /></div><div className="resource-legend"><span><i className="legend-dot blue" />CPU {resources.cpu_percent ?? '—'}%</span><span><i className="legend-dot violet" />RAM {resources.memory_used_gb ?? '—'} / {resources.memory_total_gb ?? '—'} GB</span></div></section>
      <section className="panel allocation-panel"><PanelHeader title="Phân bổ theo máy ảo" subtitle="Cấu hình khai báo, chưa phải mức sử dụng runtime" />{vms.map((vm) => <div className="allocation-row" key={vm.id}><div><strong>{vm.name}</strong><span>{vm.hypervisor}</span></div><div className="allocation-values"><b>{vm.cpu} <small>vCPU</small></b><b>{vm.memory_gb} <small>GB RAM</small></b></div></div>)}</section>
    </div>
  </>;
}

export default ResourcesPage;

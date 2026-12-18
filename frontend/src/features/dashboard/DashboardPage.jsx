import {
  Activity, CircleHelp, Cpu, Server, Shield, ShieldCheck,
} from 'lucide-react';
import {
  AlertRow, EmptyState, MetricCard, PanelHeader, ResourceGauge,
  TerminalIcon, VmRow,
} from '../../components/ui.jsx';
/** @typedef {import('../../types').LegacyDashboardRecord} LegacyDashboardRecord */
/** @typedef {import('../../types').LegacyVMRecord} LegacyVMRecord */
/** @typedef {import('../../types').LegacyAlertRecord} LegacyAlertRecord */

/** @param {{dashboard: LegacyDashboardRecord, vms: LegacyVMRecord[], alerts: LegacyAlertRecord[], onNavigate: (path: string) => void}} props */
function DashboardPage({ dashboard, vms, alerts, onNavigate }) {
  const metrics = dashboard.resources || {};
  const active = alerts.filter((item) => item.status === 'open');
  const highPriority = active.filter((item) => item.level >= 10).length;
  return <>
    <div className="metric-grid">
      <MetricCard title="Máy ảo" value={dashboard.vms?.total ?? 0} sub={`${dashboard.vms?.running ?? 0} đang chạy`} icon={Server} color="blue" detail={`${dashboard.vms?.stopped ?? 0} đã tắt`} />
      <MetricCard title="Cảnh báo cần xử lý" value={dashboard.alerts_open ?? 0} sub={highPriority ? `${highPriority} mức nghiêm trọng cao` : 'Không có mức nghiêm trọng cao'} icon={Shield} color={highPriority ? 'red' : 'green'} detail="Sự kiện đang mở" />
      <MetricCard title="CPU máy chủ" value={metrics.cpu_percent == null ? '—' : `${metrics.cpu_percent}%`} sub="Windows Host" icon={Cpu} color="violet" detail="Đo tại host" />
      <MetricCard title="RAM máy chủ" value={metrics.memory_percent == null ? '—' : `${metrics.memory_percent}%`} sub={metrics.memory_used_gb == null ? 'Chưa có dữ liệu' : `${metrics.memory_used_gb} / ${metrics.memory_total_gb} GB`} icon={Activity} color="amber" detail="Đo tại host" />
    </div>

    <div className="dashboard-grid">
      <section className="panel vm-panel">
        <PanelHeader title="Máy ảo trong lab" subtitle="Tổng quan theo hypervisor" action="Xem tất cả" onAction={() => onNavigate('vms')} />
        <div className="vm-list compact-list">{vms.slice(0, 4).map((vm) => <VmRow key={vm.id} vm={vm} compact />)}</div>
      </section>

      <section className="panel resource-panel">
        <PanelHeader title="Tài nguyên máy chủ" subtitle="Windows Host" action="Chi tiết" onAction={() => onNavigate('resources')} />
        <div className="resource-overview">
          <ResourceGauge label="CPU" value={metrics.cpu_percent} color="blue" suffix="%" />
          <ResourceGauge label="RAM" value={metrics.memory_percent} color="violet" suffix="%" />
        </div>
        <div className="resource-footnote"><span className="mini-dot blue-dot" />Số liệu của host · làm mới 15 giây</div>
      </section>

      <section className="panel alert-panel">
        <PanelHeader title="Cảnh báo gần đây" subtitle={`${active.length} cảnh báo chưa xác nhận`} action="Mở trung tâm" onAction={() => onNavigate('alerts')} />
        <div className="alert-list">{alerts.slice(0, 3).map((alert) => <AlertRow key={alert.id} alert={alert} compact />)}{alerts.length === 0 && <EmptyState text="Chưa có sự kiện." />}</div>
      </section>

      <section className="panel topology-panel">
        <PanelHeader title="Topology mạng" subtitle="Phân đoạn host-only" action="Xem mạng lab" onAction={() => onNavigate('networks')} />
        <div className="topology-mini">
          <div className="topo-host"><div className="topo-node host-node"><Server size={17} /></div><span>Windows Host</span></div>
          <div className="topo-branches"><div /><div /></div>
          <div className="topo-guests"><div className="topo-guest"><div className="topo-node guest-blue"><TerminalIcon /></div><span>VirtualBox</span><small>Kali Linux</small></div><div className="topo-guest"><div className="topo-node guest-orange"><ShieldCheck size={17} /></div><span>VMware</span><small>Wazuh · Server</small></div></div>
        </div>
      </section>
    </div>
    <div className="demo-note"><span className="demo-note-icon"><CircleHelp size={16} /></span><div><strong>{dashboard.mode === 'live' ? 'Chế độ live' : 'Dữ liệu demo'}</strong><span>{dashboard.mode === 'live' ? 'Trạng thái VM lấy từ hypervisor đã cấu hình. Tài nguyên hiện là số liệu trên Windows Host.' : 'Máy ảo và cảnh báo đang hiển thị là dữ liệu mẫu. Chuyển CYBERLAB_MODE=live sau khi cài và khai báo hypervisor.'}</span></div></div>
  </>;
}

export default DashboardPage;

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity, AlertTriangle, ArrowDownRight, ArrowUpRight, Bell, Check,
  ChevronDown, CircleHelp, Clock3, Cpu, FileClock, LayoutDashboard,
  LoaderCircle, LockKeyhole, Menu, Network, Play, RefreshCw, Server,
  Shield, ShieldCheck, Square, X,
} from 'lucide-react';

import { api } from './services/api.js';
import { formatDate } from './utils/format.js';
import DashboardPage from './features/dashboard/DashboardPage.jsx';
import VMPage from './features/vms/VMPage.jsx';
import ResourcesPage from './features/resources/ResourcesPage.jsx';
import AlertsPage from './features/alerts/AlertsPage.jsx';
import NetworksPage from './features/networks/NetworksPage.jsx';
import AuditPage from './features/audit/AuditPage.jsx';

const NAV = [
  { id: 'dashboard', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'vms', label: 'Quản lý máy ảo', icon: Server },
  { id: 'resources', label: 'Tài nguyên', icon: Activity },
  { id: 'alerts', label: 'Cảnh báo an ninh', icon: Shield },
  { id: 'networks', label: 'Mạng Lab', icon: Network },
  { id: 'audit', label: 'Nhật ký kiểm toán', icon: FileClock },
];

function App() {
  const [page, setPage] = useState('dashboard');
  const [data, setData] = useState({});
  const [health, setHealth] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [mobileNav, setMobileNav] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(new Date());

  const loadData = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const [h, dashboard, vms, resources, alerts, networks, audit] = await Promise.all([
        api('/api/v1/health'), api('/api/dashboard'), api('/api/vms'), api('/api/resources'),
        api('/api/alerts'), api('/api/networks'), api('/api/audit-logs'),
      ]);
      setHealth(h);
      setData({ dashboard, vms: vms.items, resources, alerts: alerts.items, networks: networks.items, networkNotice: networks.notice, networkUplink: networks.uplink, networkHost: networks.host, audit: audit.items });
      setError('');
      setLastUpdate(new Date());
    } catch (err) {
      setError(err.message || 'Không kết nối được API. Hãy khởi động backend.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    const timer = window.setInterval(() => loadData(true), 15000);
    return () => window.clearInterval(timer);
  }, [loadData]);

  const current = NAV.find((item) => item.id === page) || NAV[0];
  const currentMode = data.dashboard?.mode;
  const openAlerts = useMemo(() => (data.alerts || []).filter((item) => item.status === 'open').length, [data.alerts]);

  async function vmAction(vm, action) {
    const actionName = action === 'start' ? 'khởi động' : 'tắt mềm';
    if (!window.confirm(`Bạn muốn ${actionName} máy ảo “${vm.name}” qua ${vm.hypervisor}?`)) return;
    setBusy(vm.id);
    try {
      await api(`/api/vms/${encodeURIComponent(vm.id)}/actions`, {
        method: 'POST', body: JSON.stringify({ action }),
      });
      await loadData(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy('');
    }
  }

  async function acknowledge(id) {
    setBusy(`alert-${id}`);
    try {
      await api(`/api/alerts/${id}/acknowledge`, { method: 'PUT' });
      await loadData(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy('');
    }
  }

  function navigate(id) {
    setPage(id);
    setMobileNav(false);
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark"><ShieldCheck size={22} strokeWidth={2.3} /></div>
          <div><strong>CyberLab</strong><span>MANAGER</span></div>
          <button className="icon-button mobile-close" onClick={() => setMobileNav(false)} aria-label="Đóng menu"><X size={18} /></button>
        </div>

        <div className="workspace-switch">
          <div className="workspace-icon"><Server size={17} /></div>
          <div className="workspace-copy"><strong>CyberLab nội bộ</strong><span>Windows Host</span></div>
          <ChevronDown size={15} className="muted" />
        </div>

        <div className="nav-heading">KHÔNG GIAN LÀM VIỆC</div>
        <nav className="main-nav">
          {NAV.map(({ id, label, icon: Icon }) => (
            <button key={id} className={`nav-item ${page === id ? 'active' : ''}`} onClick={() => navigate(id)}>
              <Icon size={18} strokeWidth={1.9} /><span>{label}</span>
              {id === 'alerts' && openAlerts > 0 && <span className="nav-count">{openAlerts}</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="side-help"><div className="help-icon"><CircleHelp size={17} /></div><div><strong>Lab an toàn</strong><span>Mạng host-only</span></div><span className="online-dot" /></div>
          <div className="user-card"><div className="avatar">CL</div><div className="user-copy"><strong>Lab Operator</strong><span>Quản trị viên</span></div><ChevronDown size={15} className="muted" /></div>
        </div>
      </aside>

      {mobileNav && <button className="mobile-backdrop" aria-label="Đóng menu" onClick={() => setMobileNav(false)} />}

      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Mở menu"><Menu size={20} /></button>
          <div className="breadcrumbs"><span>CyberLab</span><span className="crumb-separator">/</span><strong>{current.label}</strong></div>
          <div className="topbar-right">
            <div className={`connection-state ${health ? 'connected' : 'disconnected'}`}><span className="status-dot" />{health ? 'API đang hoạt động' : 'API chưa kết nối'}</div>
            <button className="icon-button refresh-button" onClick={() => loadData()} title="Làm mới dữ liệu" aria-label="Làm mới"><RefreshCw size={17} className={loading ? 'spin' : ''} /></button>
            <button className="icon-button notification-button" onClick={() => navigate('alerts')} title="Cảnh báo"><Bell size={18} />{openAlerts > 0 && <i />}</button>
          </div>
        </header>

        <section className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">BẢNG ĐIỀU KHIỂN LAB</div>
              <h1>{current.label}</h1>
              <p>{pageDescription(page)}</p>
            </div>
            <div className="page-meta">
              <span className={`mode-badge ${currentMode === 'live' ? 'mode-live' : ''}`}><span />{currentMode === 'live' ? 'LIVE' : currentMode === 'demo' ? 'DEMO' : 'CONNECTED'}</span>
              <span className="updated-at"><Clock3 size={14} /> Cập nhật {formatDate(lastUpdate)}</span>
            </div>
          </div>

          {error && <div className="error-banner"><AlertTriangle size={17} /><span>{error}</span><button onClick={() => setError('')} aria-label="Đóng"><X size={16} /></button></div>}
          {loading && !health ? <LoadingState /> : <PageView page={page} data={data} health={health} busy={busy} onNavigate={navigate} onVmAction={vmAction} onAcknowledge={acknowledge} />}
          <footer className="footer"><span>CyberLab Manager <b>·</b> Bản thử nghiệm 0.1</span><span><LockKeyhole size={13} /> API mặc định chỉ lắng nghe trên máy này</span></footer>
        </section>
      </main>
    </div>
  );
}

function pageDescription(page) {
  return {
    dashboard: 'Tình trạng máy ảo, tài nguyên và sự kiện an ninh của môi trường lab.',
    vms: 'Theo dõi máy ảo trên VirtualBox và VMware từ một giao diện.',
    resources: 'Sử dụng tài nguyên của Windows Host đang chạy CyberLab Manager.',
    alerts: 'Cảnh báo được tiếp nhận từ Wazuh và nhật ký của lab.',
    networks: 'Topology mạng dự kiến cho lab đa hypervisor.',
    audit: 'Lịch sử thao tác quản trị và tiếp nhận sự kiện.',
  }[page];
}

function PageView({ page, data, health, busy, onNavigate, onVmAction, onAcknowledge }) {
  if (!health) return <div className="connect-card"><div className="connect-icon"><Server size={23} /></div><h2>Chưa kết nối được backend</h2><p>Khởi động API tại <code>http://127.0.0.1:8000</code>, sau đó tải lại trang.</p><div className="connect-command">cd backend <span>→</span> uvicorn main:app --reload</div></div>;
  switch (page) {
    case 'vms': return <VMPage vms={data.vms || []} mode={data.dashboard?.mode} busy={busy} onAction={onVmAction} />;
    case 'resources': return <ResourcesPage resources={data.resources || {}} vms={data.vms || []} mode={data.dashboard?.mode} />;
    case 'alerts': return <AlertsPage alerts={data.alerts || []} busy={busy} onAcknowledge={onAcknowledge} />;
    case 'networks': return <NetworksPage networks={data.networks || []} notice={data.networkNotice} uplink={data.networkUplink} host={data.networkHost} />;
    case 'audit': return <AuditPage logs={data.audit || []} />;
    default: return <DashboardPage dashboard={data.dashboard || {}} vms={data.vms || []} alerts={data.alerts || []} onNavigate={onNavigate} />;
  }
}

function LoadingState() {
  return <div className="loading-state"><LoaderCircle className="spin" size={26} /><span>Đang tải dữ liệu lab…</span></div>;
}


export default App;

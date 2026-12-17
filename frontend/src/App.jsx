import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity, FileClock, LayoutDashboard, LogOut, Menu, Network,
  Server, Shield, ShieldCheck, Users, X,
} from 'lucide-react';
import { api, setCsrfToken } from './services/api.js';
import LoginPage from './features/auth/LoginPage.jsx';
import OverviewPage from './features/dashboard/OverviewPage.jsx';
import UsersPage from './features/users/UsersPage.jsx';
import RolesPage from './features/roles/RolesPage.jsx';
import ProfilePage from './features/profile/ProfilePage.jsx';
import AuditLogsPage from './features/audit/AuditLogsPage.jsx';
import VMPage from './features/vms/VMPage.jsx';
import ResourcesPage from './features/resources/ResourcesPage.jsx';
import AlertsPage from './features/alerts/AlertsPage.jsx';
import NetworksPage from './features/networks/NetworksPage.jsx';
import './styles/vertical-slice.css';

const NAV = [
  { id: 'dashboard', path: '/dashboard', label: 'Overview', icon: LayoutDashboard, permission: 'inventory:read' },
  { id: 'users', path: '/users', label: 'Users', icon: Users, permission: 'users:manage' },
  { id: 'roles', path: '/roles', label: 'Roles & permissions', icon: ShieldCheck, permission: 'roles:read' },
  { id: 'vms', path: '/vms', label: 'Virtual machines', icon: Server, permission: 'inventory:read' },
  { id: 'resources', path: '/resources', label: 'Host resources', icon: Activity, permission: 'inventory:read' },
  { id: 'alerts', path: '/alerts', label: 'Security alerts', icon: Shield, permission: 'security:raw:read' },
  { id: 'networks', path: '/networks', label: 'Lab networks', icon: Network, permission: 'inventory:read' },
  { id: 'audit', path: '/audit', label: 'Audit logs', icon: FileClock, permission: 'audit:read' },
  { id: 'profile', path: '/profile', label: 'My profile', icon: Users, permission: null },
];

const ROUTES = new Set(NAV.map((item) => item.path));

function App() {
  const [path, setPath] = useState(window.location.pathname || '/dashboard');
  const [authState, setAuthState] = useState('checking');
  const [user, setUser] = useState(null);
  const [permissions, setPermissions] = useState([]);
  const [loginError, setLoginError] = useState('');
  const [loginBusy, setLoginBusy] = useState(false);
  const [apiHealthy, setApiHealthy] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const requestedPathRef = useRef(window.location.pathname || '/dashboard');

  const navigate = useCallback((nextPath, replace = false) => {
    const safePath = ROUTES.has(nextPath) || nextPath === '/login' ? nextPath : '/dashboard';
    if (replace) window.history.replaceState({}, '', safePath);
    else if (window.location.pathname !== safePath) window.history.pushState({}, '', safePath);
    setPath(safePath);
    setMobileNav(false);
  }, []);

  useEffect(() => {
    const onPopState = () => setPath(window.location.pathname || '/dashboard');
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    if (path !== '/login') requestedPathRef.current = path;
  }, [path]);

  const expireSession = useCallback(() => {
    setCsrfToken('');
    setUser(null);
    setPermissions([]);
    setAuthState('signed-out');
    navigate('/login', true);
  }, [navigate]);

  useEffect(() => {
    const handleUnauthorized = () => expireSession();
    window.addEventListener('cyberlab:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('cyberlab:unauthorized', handleUnauthorized);
  }, [expireSession]);

  useEffect(() => {
    let active = true;
    api('/api/v1/health').then(() => { if (active) setApiHealthy(true); }).catch(() => { if (active) setApiHealthy(false); });
    api('/api/v1/auth/me')
      .then((result) => {
        if (!active) return;
        setCsrfToken(result.csrf_token);
        setUser(result.user);
        setPermissions(result.permissions);
        setAuthState('signed-in');
        if (window.location.pathname === '/login') navigate('/dashboard', true);
      })
      .catch((reason) => {
        if (!active) return;
        setAuthState('signed-out');
        if (reason.status === 401) {
          if (window.location.pathname !== '/login') {
            requestedPathRef.current = window.location.pathname || '/dashboard';
            navigate('/login', true);
          }
          setLoginError('');
        } else {
          setLoginError(reason.message);
        }
      });
    return () => { active = false; };
  }, [navigate]);

  const allowedNavigation = useMemo(
    () => NAV.filter((item) => item.permission == null || permissions.includes(item.permission)),
    [permissions],
  );

  async function login(credentials) {
    setLoginBusy(true);
    setLoginError('');
    try {
      const result = await api('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify(credentials),
      });
      setCsrfToken(result.csrf_token);
      const profile = await api('/api/v1/auth/me');
      setUser(profile.user);
      setPermissions(profile.permissions);
      setAuthState('signed-in');
      const nextPath = ROUTES.has(requestedPathRef.current) ? requestedPathRef.current : '/dashboard';
      navigate(nextPath, true);
    } catch (reason) {
      setCsrfToken('');
      setLoginError(reason.message);
    } finally {
      setLoginBusy(false);
    }
  }

  async function logout() {
    try {
      await api('/api/v1/auth/logout', { method: 'POST' });
    } catch (reason) {
      if (reason.status !== 401) setLoginError(reason.message);
    } finally {
      expireSession();
    }
  }

  if (authState === 'checking') return <main className="slice-loading">Checking your session…</main>;
  if (!user || path === '/login') {
    return <LoginPage onLogin={login} error={loginError} busy={loginBusy} />;
  }

  const current = NAV.find((item) => item.path === path) || NAV[0];
  const isAllowed = current.permission == null || permissions.includes(current.permission);

  return (
    <div className="slice-shell">
      <aside className={`slice-sidebar ${mobileNav ? 'is-open' : ''}`}>
        <div className="slice-brand"><span><ShieldCheck size={21} /></span><div><strong>CyberLab</strong><small>MANAGER</small></div><button className="slice-icon-button slice-close-nav" onClick={() => setMobileNav(false)} aria-label="Close navigation"><X size={18} /></button></div>
        <div className="slice-workspace"><span className="slice-workspace-mark"><Server size={16} /></span><div><strong>Local workspace</strong><small>Windows host</small></div></div>
        <p className="slice-nav-label">WORKSPACE</p>
        <nav className="slice-nav" aria-label="Main navigation">
          {allowedNavigation.map(({ id, path: target, label, icon: Icon }) => (
            <a key={id} href={target} className={`slice-nav-item ${current.id === id ? 'is-current' : ''}`} aria-current={current.id === id ? 'page' : undefined} onClick={(event) => { event.preventDefault(); navigate(target); }}>
              <Icon size={17} /><span>{label}</span>
            </a>
          ))}
        </nav>
        <div className="slice-sidebar-bottom"><span className={`slice-health-dot ${apiHealthy ? 'is-good' : ''}`} />{apiHealthy ? 'Local API online' : 'API unavailable'}</div>
      </aside>
      {mobileNav && <button className="slice-backdrop" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <main className="slice-main">
        <header className="slice-topbar"><button className="slice-icon-button slice-open-nav" onClick={() => setMobileNav(true)} aria-label="Open navigation"><Menu size={19} /></button><div className="slice-breadcrumb">CyberLab <span>/</span> <strong>{current.label}</strong></div><div className="slice-account"><div className="slice-avatar">{user.display_name.slice(0, 1).toUpperCase()}</div><div className="slice-account-copy"><strong>{user.display_name}</strong><small>{user.role}</small></div><button className="slice-logout" onClick={logout}><LogOut size={15} /><span>Sign out</span></button></div></header>
        <section className="slice-content">
          {!isAllowed ? <div className="slice-denied"><h1>Access denied</h1><p>Your account does not have permission to view this page.</p></div> : <PageContent page={current.id} user={user} permissions={permissions} onPasswordChanged={expireSession} />}
          <footer className="slice-footer"><span>CyberLab Manager</span><span>Backend and database are local-only</span></footer>
        </section>
      </main>
    </div>
  );
}

function PageContent({ page, user, permissions, onPasswordChanged }) {
  switch (page) {
    case 'users': return <UsersPage currentUser={user} />;
    case 'roles': return <RolesPage canManage={permissions.includes('roles:manage')} />;
    case 'profile': return <ProfilePage user={user} permissions={permissions} onPasswordChanged={onPasswordChanged} />;
    case 'audit': return <AuditLogsPage />;
    case 'vms':
    case 'resources':
    case 'alerts':
    case 'networks': return <LegacyPage page={page} />;
    default: return <OverviewPage />;
  }
}

function LegacyPage({ page }) {
  const [data, setData] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      if (page === 'vms') {
        const result = await api('/api/vms');
        setData({ vms: result.items, mode: result.mode });
      } else if (page === 'resources') {
        const [resources, vms] = await Promise.all([api('/api/resources'), api('/api/vms')]);
        setData({ resources, vms: vms.items });
      } else if (page === 'alerts') {
        const result = await api('/api/alerts');
        setData({ alerts: result.items });
      } else if (page === 'networks') {
        const result = await api('/api/networks');
        setData({ networks: result.items, notice: result.notice, uplink: result.uplink, host: result.host });
      }
      setError('');
    } catch (reason) {
      setError(reason.message);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(); }, [load]);

  async function acknowledge(id) {
    setBusy(`alert-${id}`);
    try {
      await api(`/api/alerts/${id}/acknowledge`, { method: 'PUT' });
      await load();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setBusy('');
    }
  }

  if (loading) return <div className="slice-loading">Loading data from PostgreSQL…</div>;
  if (error) return <div className="slice-page"><div className="slice-alert" role="alert">{error}</div><button className="slice-button" onClick={load}>Retry</button></div>;
  if (page === 'vms') return <div className="legacy-feature"><VMPage vms={data.vms || []} mode={data.mode} /></div>;
  if (page === 'resources') return <div className="legacy-feature"><ResourcesPage resources={data.resources || {}} vms={data.vms || []} /></div>;
  if (page === 'alerts') return <div className="legacy-feature"><AlertsPage alerts={data.alerts || []} busy={busy} onAcknowledge={acknowledge} /></div>;
  return <div className="legacy-feature"><NetworksPage networks={data.networks || []} notice={data.notice} uplink={data.uplink} host={data.host} /></div>;
}

export default App;

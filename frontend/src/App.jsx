import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import {
  Activity, Boxes, FileClock, LayoutDashboard, ListTodo, LogOut, Menu, Network,
  Server, Shield, ShieldCheck, Users, X,
} from 'lucide-react';
import { api, setCsrfToken } from './services/api.js';
import { ApiError } from './services/api.js';
import { resolveAppPath } from './routePaths.js';
import { errorMessage } from './utils/errors.js';
import LoginPage from './features/auth/LoginPage.jsx';
import OverviewPage from './features/dashboard/OverviewPage.jsx';
import UsersPage from './features/users/UsersPage.jsx';
import RolesPage from './features/roles/RolesPage.jsx';
import ProfilePage from './features/profile/ProfilePage.jsx';
import AuditLogsPage from './features/audit/AuditLogsPage.jsx';
import VMsPage from './features/inventory/VMsPage.jsx';
import AssetsPage from './features/inventory/AssetsPage.jsx';
import JobsPage from './features/jobs/JobsPage.jsx';
import ResourcesPage from './features/resources/ResourcesPage.jsx';
import AlertsPage from './features/alerts/AlertsPage.jsx';
import NetworksPage from './features/networks/NetworksPage.jsx';
import './styles/vertical-slice.css';
import './styles/workflows.css';

const NAV = [
  { id: 'dashboard', path: '/dashboard', label: 'Overview', icon: LayoutDashboard, permission: 'inventory:read' },
  { id: 'users', path: '/users', label: 'Users', icon: Users, permission: 'users:manage' },
  { id: 'roles', path: '/roles', label: 'Roles & permissions', icon: ShieldCheck, permission: 'roles:read' },
  { id: 'vms', path: '/vms', label: 'Virtual machines', icon: Server, permission: 'inventory:read' },
  { id: 'assets', path: '/assets', label: 'Assets', icon: Boxes, permission: 'inventory:read' },
  { id: 'jobs', path: '/jobs', label: 'VM jobs', icon: ListTodo, permission: 'jobs:read' },
  { id: 'resources', path: '/resources', label: 'Host resources', icon: Activity, permission: 'inventory:read' },
  { id: 'alerts', path: '/alerts', label: 'Security alerts', icon: Shield, permission: 'security:raw:read' },
  { id: 'networks', path: '/networks', label: 'Lab networks', icon: Network, permission: 'inventory:read' },
  { id: 'audit', path: '/audit', label: 'Audit logs', icon: FileClock, permission: 'audit:read' },
  { id: 'profile', path: '/profile', label: 'My profile', icon: Users, permission: null },
];

const ROUTES = new Set(NAV.map((item) => item.path));
const MOBILE_NAV_QUERY = '(max-width: 820px)';

/** @param {() => void} onChange */
function subscribeToMobileNavigation(onChange) {
  const query = window.matchMedia(MOBILE_NAV_QUERY);
  query.addEventListener('change', onChange);
  return () => query.removeEventListener('change', onChange);
}

function getMobileNavigationSnapshot() {
  return window.matchMedia(MOBILE_NAV_QUERY).matches;
}

function App() {
  const initialPath = resolveAppPath(window.location.pathname, ROUTES);
  const [path, setPath] = useState(initialPath);
  const [authState, setAuthState] = useState(/** @type {'checking' | 'signed-in' | 'signed-out'} */ ('checking'));
  const [user, setUser] = useState(/** @type {import('./types').UserPublic | null} */ (null));
  const [permissions, setPermissions] = useState(/** @type {string[]} */ ([]));
  const [loginError, setLoginError] = useState('');
  const [loginBusy, setLoginBusy] = useState(false);
  const [apiHealthy, setApiHealthy] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const isMobile = useSyncExternalStore(subscribeToMobileNavigation, getMobileNavigationSnapshot, () => false);
  const requestedPathRef = useRef(initialPath);
  const sidebarRef = useRef(/** @type {HTMLElement | null} */ (null));
  const closeNavButtonRef = useRef(/** @type {HTMLButtonElement | null} */ (null));
  const openNavButtonRef = useRef(/** @type {HTMLButtonElement | null} */ (null));
  const mobileNavWasOpenRef = useRef(false);

  useEffect(() => {
    const sidebar = sidebarRef.current;
    if (!sidebar) return;
    sidebar.toggleAttribute('inert', isMobile && !mobileNav);
  }, [isMobile, mobileNav]);

  useEffect(() => {
    if (isMobile && mobileNav) {
      closeNavButtonRef.current?.focus();
      mobileNavWasOpenRef.current = true;
      return;
    }
    if (isMobile && mobileNavWasOpenRef.current) {
      openNavButtonRef.current?.focus();
    } else if (!isMobile && closeNavButtonRef.current === document.activeElement) {
      sidebarRef.current?.querySelector('a')?.focus();
    }
    mobileNavWasOpenRef.current = false;
  }, [isMobile, mobileNav]);

  const navigate = useCallback(/** @param {string} nextPath @param {boolean} [replace] */ (nextPath, replace = false) => {
    const safePath = resolveAppPath(nextPath, ROUTES);
    if (replace) window.history.replaceState({}, '', safePath);
    else if (window.location.pathname !== safePath) window.history.pushState({}, '', safePath);
    setPath(safePath);
    setMobileNav(false);
  }, []);

  useEffect(() => {
    const currentPath = window.location.pathname;
    const safePath = resolveAppPath(currentPath, ROUTES);
    if (safePath !== currentPath) window.history.replaceState({}, '', safePath);
    const onPopState = () => {
      const nextPath = window.location.pathname;
      const resolvedPath = resolveAppPath(nextPath, ROUTES);
      if (resolvedPath !== nextPath) window.history.replaceState({}, '', resolvedPath);
      setPath(resolvedPath);
    };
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
        if (reason instanceof ApiError && reason.status === 401) {
          if (window.location.pathname !== '/login') {
            requestedPathRef.current = window.location.pathname || '/dashboard';
            navigate('/login', true);
          }
          setLoginError('');
        } else {
          setLoginError(errorMessage(reason, 'Unable to check the current session.'));
        }
      });
    return () => { active = false; };
  }, [navigate]);

  const allowedNavigation = useMemo(
    () => NAV.filter((item) => item.permission == null || permissions.includes(item.permission)),
    [permissions],
  );

  /** @param {import('./types').LoginCredentials} credentials */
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
      setLoginError(errorMessage(reason, 'Sign in failed.'));
    } finally {
      setLoginBusy(false);
    }
  }

  async function logout() {
    try {
      await api('/api/v1/auth/logout', { method: 'POST' });
    } catch (reason) {
      if (!(reason instanceof ApiError && reason.status === 401)) {
        setLoginError(errorMessage(reason, 'Sign out could not reach the server.'));
      }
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
    <div className="slice-shell" onKeyDown={(event) => { if (event.key === 'Escape' && mobileNav) setMobileNav(false); }}>
      <aside id="cyberlab-sidebar" ref={sidebarRef} aria-hidden={isMobile && !mobileNav ? 'true' : undefined} className={`slice-sidebar ${mobileNav ? 'is-open' : ''}`}>
        <div className="slice-brand"><span><ShieldCheck size={21} aria-hidden="true" focusable="false" /></span><div><strong>CyberLab</strong><small>MANAGER</small></div><button ref={closeNavButtonRef} className="slice-icon-button slice-close-nav" onClick={() => setMobileNav(false)} aria-label="Close navigation" tabIndex={isMobile && !mobileNav ? -1 : undefined}><X size={18} aria-hidden="true" focusable="false" /></button></div>
        <div className="slice-workspace"><span className="slice-workspace-mark"><Server size={16} aria-hidden="true" focusable="false" /></span><div><strong>Local workspace</strong><small>Windows host</small></div></div>
        <p className="slice-nav-label">WORKSPACE</p>
        <nav className="slice-nav" aria-label="Main navigation">
          {allowedNavigation.map(({ id, path: target, label, icon: Icon }) => (
            <a key={id} href={target} tabIndex={isMobile && !mobileNav ? -1 : undefined} className={`slice-nav-item ${current.id === id ? 'is-current' : ''}`} aria-current={current.id === id ? 'page' : undefined} onClick={(event) => { event.preventDefault(); navigate(target); }}>
              <Icon size={17} aria-hidden="true" focusable="false" /><span>{label}</span>
            </a>
          ))}
        </nav>
        <div className="slice-sidebar-bottom"><span className={`slice-health-dot ${apiHealthy ? 'is-good' : ''}`} />{apiHealthy ? 'Local API online' : 'API unavailable'}</div>
      </aside>
      {mobileNav && <button className="slice-backdrop" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <main className="slice-main">
        <header className="slice-topbar"><button ref={openNavButtonRef} className="slice-icon-button slice-open-nav" onClick={() => setMobileNav(true)} aria-label="Open navigation" aria-expanded={mobileNav} aria-controls="cyberlab-sidebar"><Menu size={19} aria-hidden="true" focusable="false" /></button><div className="slice-breadcrumb">CyberLab <span>/</span> <strong>{current.label}</strong></div><div className="slice-account"><div className="slice-avatar">{user.display_name.slice(0, 1).toUpperCase()}</div><div className="slice-account-copy"><strong>{user.display_name}</strong><small>{user.role}</small></div><button className="slice-logout" aria-label="Sign out" onClick={logout}><LogOut size={15} aria-hidden="true" focusable="false" /><span>Sign out</span></button></div></header>
        <section className="slice-content">
          {!isAllowed ? <div className="slice-denied"><h1>Access denied</h1><p>Your account does not have permission to view this page.</p></div> : <PageContent page={current.id} user={user} permissions={permissions} onPasswordChanged={expireSession} />}
          <footer className="slice-footer"><span>CyberLab Manager</span><span>Backend and database are local-only</span></footer>
        </section>
      </main>
    </div>
  );
}

/** @param {{page: string, user: import('./types').UserPublic, permissions: string[], onPasswordChanged: () => void}} props */
function PageContent({ page, user, permissions, onPasswordChanged }) {
  switch (page) {
    case 'users': return <UsersPage currentUser={user} />;
    case 'roles': return <RolesPage canManage={permissions.includes('roles:manage')} />;
    case 'profile': return <ProfilePage user={user} permissions={permissions} onPasswordChanged={onPasswordChanged} />;
    case 'audit': return <AuditLogsPage />;
    case 'vms': return <VMsPage permissions={permissions} />;
    case 'assets': return <AssetsPage permissions={permissions} />;
    case 'jobs': return <JobsPage permissions={permissions} />;
    case 'resources':
    case 'alerts':
    case 'networks': return <LegacyPage page={page} />;
    default: return <OverviewPage />;
  }
}

/** @param {{page: 'resources' | 'alerts' | 'networks'}} props */
function LegacyPage({ page }) {
  const [data, setData] = useState(/** @type {{ resources?: import('./types').HostResourceRecord, vms?: import('./types').LegacyVMRecord[], alerts?: import('./types').LegacyAlertRecord[], networks?: import('./types').NetworkRecord[], notice?: string, uplink?: import('./types').NetworkUplink, host?: import('./types').NetworkHost }} */ ({}));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      if (page === 'resources') {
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
      setError(errorMessage(reason, 'The requested data could not be loaded.'));
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(); }, [load]);

  /** @param {number | string} id */
  async function acknowledge(id) {
    setBusy(`alert-${id}`);
    try {
      await api(`/api/alerts/${id}/acknowledge`, { method: 'PUT' });
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The alert could not be acknowledged.'));
    } finally {
      setBusy('');
    }
  }

  if (loading) return <div className="slice-loading">Loading data from PostgreSQL…</div>;
  if (error) return <div className="slice-page"><div className="slice-alert" role="alert">{error}</div><button className="slice-button" onClick={load}>Retry</button></div>;
  if (page === 'resources') return <div className="legacy-feature"><ResourcesPage resources={data.resources || {}} vms={data.vms || []} /></div>;
  if (page === 'alerts') return <div className="legacy-feature"><AlertsPage alerts={data.alerts || []} busy={busy} onAcknowledge={acknowledge} /></div>;
  return <div className="legacy-feature"><NetworksPage networks={data.networks || []} notice={data.notice} uplink={data.uplink} host={data.host} /></div>;
}

export default App;

import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight } from '../../utils/actions.js';
/** @typedef {import('../../types').RoleRecord} RoleRecord */
/** @typedef {import('../../types').UserRecord} UserRecord */
/** @typedef {import('../../types').UserForm} UserForm */

const EMPTY_FORM = { username: '', display_name: '', password: '', role_id: '' };

/** @param {{currentUser: import('../../types').UserPublic}} props */
export default function UsersPage({ currentUser }) {
  const [users, setUsers] = useState(/** @type {UserRecord[]} */ ([]));
  const [roles, setRoles] = useState(/** @type {RoleRecord[]} */ ([]));
  const [form, setForm] = useState(/** @type {UserForm} */ (EMPTY_FORM));
  const [editingId, setEditingId] = useState(/** @type {number | null} */ (null));
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [savingId, setSavingId] = useState(/** @type {number | null} */ (null));
  const [resettingId, setResettingId] = useState(/** @type {number | null} */ (null));
  const [resetPassword, setResetPassword] = useState('');
  const [search, setSearch] = useState('');
  const inFlightRef = useRef(new Set());

  const load = useCallback(async () => {
    setBusy(true);
    try {
      const [userResult, roleResult] = await Promise.all([
        api('/api/v1/users?page=1&page_size=100'),
        api('/api/v1/roles'),
      ]);
      setUsers(userResult.items);
      setRoles(roleResult.items);
      setError('');
    } catch (reason) {
      setError(errorMessage(reason, 'User records could not be loaded.'));
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const visibleUsers = users.filter((user) => `${user.username} ${user.display_name} ${user.role} ${user.active ? 'active' : 'disabled'}`.toLowerCase().includes(search.trim().toLowerCase()));

  /** @param {UserRecord} user */
  function startEdit(user) {
    setEditingId(user.id);
    setForm({ username: user.username, display_name: user.display_name, password: '', role_id: String(user.role_id) });
    setNotice('');
  }

  function resetForm() {
    setEditingId(null);
    setForm(EMPTY_FORM);
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submit(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'user-save', async () => {
    setError('');
    setNotice('');
    const body = editingId
      ? { display_name: form.display_name, role_id: Number(form.role_id) }
      : { ...form, role_id: Number(form.role_id) };
    setBusy(true);
    try {
      await api(editingId ? `/api/v1/users/${editingId}` : '/api/v1/users', {
        method: editingId ? 'PATCH' : 'POST',
        body: JSON.stringify(body),
      });
      setNotice(editingId ? 'User updated.' : 'User created.');
      resetForm();
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The user could not be saved.'));
    } finally {
      setBusy(false);
    }
    });
  }

  /** @param {UserRecord} user @param {boolean} active */
  async function setActive(user, active) {
    const verb = active ? 'Enable' : 'Disable';
    await runSingleFlight(inFlightRef.current, `user-status:${user.id}`, async () => {
    await confirmThenRun(`${verb} ${user.username}?${active ? '' : ' Existing sessions will be revoked.'}`, async () => {
    setError('');
    setNotice('');
    setSavingId(user.id);
    try {
      if (active) {
        await api(`/api/v1/users/${user.id}`, { method: 'PATCH', body: JSON.stringify({ active: true }) });
      } else {
        await api(`/api/v1/users/${user.id}`, { method: 'DELETE' });
      }
      setNotice(active ? 'User enabled.' : 'User disabled and sessions revoked.');
      await load();
    } catch (reason) {
      setError(errorMessage(reason, 'The user status could not be changed.'));
    } finally {
      setSavingId(null);
    }
    });
    });
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submitPasswordReset(event) {
    event.preventDefault();
    if (resettingId == null) return;
    const user = users.find((item) => item.id === resettingId);
    if (!user) return;
    await runSingleFlight(inFlightRef.current, `user-password-reset:${user.id}`, async () => {
      await confirmThenRun(`Reset the password for ${user.username}? All existing sessions will be revoked.`, async () => {
        setError('');
        setNotice('');
        setSavingId(user.id);
        try {
          await api(`/api/v1/users/${user.id}/reset-password`, {
            method: 'POST',
            body: JSON.stringify({ new_password: resetPassword }),
          });
          setNotice(`Password reset for ${user.username}; existing sessions were revoked.`);
          setResettingId(null);
          setResetPassword('');
        } catch (reason) {
          setError(errorMessage(reason, 'The password could not be reset.'));
        } finally {
          setSavingId(null);
        }
      });
    });
  }

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">ACCESS CONTROL</p><h1>User management</h1><p className="slice-muted">Create accounts, assign one of the four seeded roles, update profiles, or disable access.</p></div><span className="slice-count">{users.length} users</span></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>{editingId ? 'Edit user' : 'Create user'}</h2><p>Passwords are hashed with Argon2id and never returned by the API.</p></div>{editingId && <button className="slice-button" type="button" onClick={resetForm}>Cancel edit</button>}</div>
        <form className="slice-form slice-user-form" onSubmit={submit}>
          <label>Username<input required minLength={3} maxLength={64} pattern="[A-Za-z0-9][A-Za-z0-9_.-]*" disabled={Boolean(editingId)} value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} /></label>
          <label>Display name<input required minLength={1} maxLength={120} value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} /></label>
          {!editingId && <label>Initial password<input type="password" required minLength={12} maxLength={256} autoComplete="new-password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></label>}
          <label>Role<select required value={form.role_id} onChange={(event) => setForm({ ...form, role_id: event.target.value })}><option value="">Choose role</option>{roles.map((role) => <option key={role.id} value={role.id}>{role.name}</option>)}</select></label>
          <button className="slice-primary" disabled={busy || roles.length === 0}>{editingId ? 'Save changes' : 'Create account'}</button>
        </form>
      </section>
      <section className="slice-panel">
        <div className="slice-panel-heading"><div><h2>Accounts</h2><p>Only active accounts can start sessions.</p></div><button className="slice-button" onClick={load} disabled={busy}>Refresh</button></div>
        <label className="slice-filter">Search accounts<input type="search" maxLength={128} value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Username, display name, role or status" /></label>
        {busy && !users.length ? <div className="slice-state">Loading users…</div> : visibleUsers.length === 0 ? <div className="slice-state">{users.length ? 'No accounts match this search.' : 'No users found.'}</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Username</th><th>Display name</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead><tbody>{visibleUsers.map((user) => <tr key={user.id}><td><strong>{user.username}</strong>{user.id === currentUser.id && <small className="slice-inline-tag">You</small>}</td><td>{user.display_name}</td><td><span className="slice-role-tag">{user.role}</span></td><td><span className={`slice-status ${user.active ? 'is-active' : 'is-disabled'}`}>{user.active ? 'Active' : 'Disabled'}</span></td><td><div className="slice-row-actions"><button className="slice-link" disabled={savingId === user.id} onClick={() => startEdit(user)}>Edit</button><button className="slice-link" disabled={savingId === user.id} onClick={() => { setResettingId(user.id); setResetPassword(''); setNotice(''); }}>Reset password</button>{user.active ? <button className="slice-link danger" disabled={savingId === user.id} onClick={() => setActive(user, false)}>Disable</button> : <button className="slice-link" disabled={savingId === user.id} onClick={() => setActive(user, true)}>Enable</button>}</div></td></tr>)}</tbody></table></div>}
      </section>
      {resettingId != null && users.some((user) => user.id === resettingId) && <section className="slice-panel" aria-labelledby="reset-user-password-heading"><div className="slice-panel-heading"><div><h2 id="reset-user-password-heading">Reset password</h2><p>For {users.find((user) => user.id === resettingId)?.username}. Use at least 12 characters. Existing sessions will be revoked.</p></div><button className="slice-button" type="button" onClick={() => { setResettingId(null); setResetPassword(''); }}>Cancel</button></div><form className="slice-form slice-password-form" onSubmit={submitPasswordReset}><label>New password<input type="password" autoComplete="new-password" required minLength={12} maxLength={256} value={resetPassword} onChange={(event) => setResetPassword(event.target.value)} /></label><button className="slice-primary" disabled={savingId === resettingId}>{savingId === resettingId ? 'Resetting…' : 'Reset password'}</button></form></section>}
    </div>
  );
}

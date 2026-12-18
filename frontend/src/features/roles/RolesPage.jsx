import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Check, Minus, Save } from 'lucide-react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { runSingleFlight } from '../../utils/actions.js';
/** @typedef {import('../../types').PermissionRecord} PermissionRecord */
/** @typedef {import('../../types').RoleRecord} RoleRecord */

/** @param {{canManage: boolean}} props */
export default function RolesPage({ canManage }) {
  const [roles, setRoles] = useState(/** @type {RoleRecord[]} */ ([]));
  const [permissions, setPermissions] = useState(/** @type {PermissionRecord[]} */ ([]));
  const [drafts, setDrafts] = useState(/** @type {Record<number, string[]>} */ ({}));
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(true);
  const [savingId, setSavingId] = useState(/** @type {number | null} */ (null));
  const inFlightRef = useRef(new Set());

  const load = useCallback(async () => {
    setBusy(true);
    try {
      const roleResult = /** @type {{items: RoleRecord[]}} */ (await api('/api/v1/roles'));
      const permissionResult = /** @type {{items: PermissionRecord[]}} */ (await api('/api/v1/permissions'));
      setRoles(roleResult.items);
      setPermissions(permissionResult.items);
      setDrafts(Object.fromEntries(roleResult.items.map((role) => [role.id, role.permissions])));
      setError('');
    } catch (reason) {
      setError(errorMessage(reason, 'Role permissions could not be loaded.'));
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const original = useMemo(
    () => Object.fromEntries(roles.map((role) => [role.id, [...role.permissions].sort()])),
    [roles],
  );

  /** @param {RoleRecord} role @param {string} code */
  function toggle(role, code) {
    setDrafts((current) => {
      const selected = new Set(current[role.id] || []);
      if (selected.has(code)) selected.delete(code);
      else selected.add(code);
      return { ...current, [role.id]: [...selected].sort() };
    });
    setNotice('');
  }

  /** @param {RoleRecord} role */
  function hasChanges(role) {
    return JSON.stringify([...(drafts[role.id] || [])].sort())
      !== JSON.stringify(original[role.id] || []);
  }

  /** @param {RoleRecord} role */
  async function save(role) {
    await runSingleFlight(inFlightRef.current, `role-save:${role.id}`, async () => {
    setSavingId(role.id);
    setError('');
    setNotice('');
    try {
      const updated = await api(`/api/v1/roles/${role.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ permission_codes: drafts[role.id] || [] }),
      });
      setRoles((current) => current.map((item) => item.id === updated.id ? updated : item));
      setDrafts((current) => ({ ...current, [updated.id]: updated.permissions }));
      setNotice(`Permissions saved for ${updated.name}.`);
    } catch (reason) {
      setError(errorMessage(reason, 'Permission changes could not be saved.'));
    } finally {
      setSavingId(null);
    }
    });
  }

  if (busy) return <div className="slice-state">Loading role permissions…</div>;
  if (error && !roles.length) return <div className="slice-alert" role="alert">{error}</div>;

  return (
    <div className="slice-page">
      <header className="slice-page-heading">
        <div>
          <p className="slice-eyebrow">SERVER-ENFORCED AUTHORIZATION</p>
          <h1>Roles & permissions</h1>
          <p className="slice-muted">Permission changes are checked by the API and recorded in the audit log. The built-in administrator role is fixed to prevent lockout.</p>
        </div>
        <button className="slice-button" onClick={load} disabled={busy}>Refresh</button>
      </header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      <section className="slice-panel">
        <div className="slice-table-wrap">
          <table className="slice-table permission-table">
            <thead><tr><th>Permission</th>{roles.map((role) => <th key={role.id}>{role.name}</th>)}</tr></thead>
            <tbody>{permissions.map((permission) => (
              <tr key={permission.id}>
                <th scope="row"><code>{permission.code}</code></th>
                {roles.map((role) => {
                  const allowed = (drafts[role.id] || []).includes(permission.code);
                  return (
                    <td key={role.id}>
                      {canManage && role.name !== 'admin' ? (
                        <input
                          type="checkbox"
                          aria-label={`${role.name} ${permission.code}`}
                          checked={allowed}
                          onChange={() => toggle(role, permission.code)}
                        />
                      ) : (
                        allowed ? (
                          <><Check size={17} className="permission-yes" aria-hidden="true" focusable="false" /><span className="slice-sr-only">Allowed</span></>
                        ) : (
                          <><Minus size={16} className="permission-no" aria-hidden="true" focusable="false" /><span className="slice-sr-only">Denied</span></>
                        )
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}</tbody>
            {canManage && <tfoot><tr><th scope="row">Save changes</th>{roles.map((role) => <td key={role.id}>{role.name !== 'admin' && <button className="slice-button slice-save-role" disabled={!hasChanges(role) || savingId !== null} onClick={() => save(role)} aria-label={`Save ${role.name} permissions`}>{savingId === role.id ? 'Saving…' : <><Save size={14} aria-hidden="true" focusable="false" /> Save</>}</button>}</td>)}</tr></tfoot>}
          </table>
        </div>
      </section>
      {!canManage && <p className="slice-muted">Your role can view the permission matrix but cannot change assignments.</p>}
    </div>
  );
}

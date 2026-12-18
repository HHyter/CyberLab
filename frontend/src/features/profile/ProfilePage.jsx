import { useRef, useState } from 'react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { runSingleFlight } from '../../utils/actions.js';

/** @param {{user: import('../../types').UserPublic, permissions: string[], onPasswordChanged: () => void}} props */
export default function ProfilePage({ user, permissions, onPasswordChanged }) {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const inFlightRef = useRef(new Set());

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submit(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'password-change', async () => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api('/api/v1/auth/password', {
        method: 'POST',
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setNotice('Password updated. Please sign in again.');
      setCurrentPassword('');
      setNewPassword('');
      await onPasswordChanged();
    } catch (reason) {
      setError(errorMessage(reason, 'Password update failed.'));
    } finally {
      setBusy(false);
    }
    });
  }

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">ACCOUNT</p><h1>My profile</h1><p className="slice-muted">Your account identity and effective permissions.</p></div></header>
      {error && <div className="slice-alert" role="alert">{error}</div>}
      {notice && <div className="slice-success" role="status">{notice}</div>}
      <div className="slice-profile-grid">
        <section className="slice-panel"><h2>Profile details</h2><dl className="slice-definition"><div><dt>Username</dt><dd>{user.username}</dd></div><div><dt>Display name</dt><dd>{user.display_name}</dd></div><div><dt>Role</dt><dd><span className="slice-role-tag">{user.role}</span></dd></div></dl><h3>Permissions</h3><ul className="slice-permissions">{permissions.map((permission) => <li key={permission}><code>{permission}</code></li>)}</ul></section>
        <section className="slice-panel"><h2>Change password</h2><p className="slice-muted">Use at least 12 characters. Changing your password revokes all active sessions.</p><form className="slice-form slice-password-form" onSubmit={submit}><label>Current password<input type="password" autoComplete="current-password" required maxLength={1024} value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label><label>New password<input type="password" autoComplete="new-password" required minLength={12} maxLength={256} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></label><button className="slice-primary" disabled={busy}>{busy ? 'Updating…' : 'Update password'}</button></form></section>
      </div>
    </div>
  );
}

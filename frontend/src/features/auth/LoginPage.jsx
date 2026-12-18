import { useState } from 'react';
import { ShieldCheck } from 'lucide-react';

/** @param {{onLogin: (credentials: import('../../types').LoginCredentials) => Promise<void>, error: string, busy: boolean}} props */
export default function LoginPage({ onLogin, error, busy }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function submit(event) {
    event.preventDefault();
    await onLogin({ username, password });
  }

  return (
    <main className="auth-screen">
      <section className="auth-card">
        <div className="auth-brand"><span><ShieldCheck size={25} aria-hidden="true" focusable="false" /></span><div><strong>CyberLab</strong><small>MANAGER</small></div></div>
        <p className="slice-eyebrow">LOCAL SECURITY WORKSPACE</p>
        <h1>Sign in</h1>
        <p className="slice-muted">Use your CyberLab account to continue.</p>
        {error && <div className="slice-alert" role="alert">{error}</div>}
        <form onSubmit={submit} className="auth-form">
          <label>Username<input autoComplete="username" autoFocus required minLength={3} maxLength={64} value={username} onChange={(event) => setUsername(event.target.value)} /></label>
          <label>Password<input type="password" autoComplete="current-password" required maxLength={1024} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
          <button className="slice-primary" type="submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        </form>
        <p className="auth-footnote">Accounts are created by an administrator. Public registration is disabled.</p>
      </section>
    </main>
  );
}

import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, ShieldCheck } from 'lucide-react';
import { staffLogin, type StaffSession } from '../api/client';
import './Login.css';

export function Login({ admin, onSignIn }: { admin: boolean; onSignIn: (session: StaffSession) => void }) {
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleLogin(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    setError(null);
    setLoading(true);
    const result = await staffLogin(identifier.trim(), password, admin ? 'ADMIN' : 'STAFF');
    if ('error' in result) {
      setError(result.error);
      setLoading(false);
      return;
    }
    onSignIn(result);
    navigate(admin ? '/admin' : '/dashboard', { replace: true });
  }

  return (
    <main className="login-page">
      <section className="glass-card login-card" aria-labelledby="login-title">
        <div className="login-mark"><ShieldCheck size={26} aria-hidden="true" /></div>
        <p className="login-product">Exam Monitoring</p>
        <h1 id="login-title">{admin ? 'Administrator sign-in' : 'Staff sign-in'}</h1>
        <p className="login-description">
          {admin ? 'Manage staff accounts and exam operations.' : 'Manage exams and review student activity.'}
        </p>

        <form className="login-form" onSubmit={handleLogin}>
          {error && <p className="inline-error" role="alert">{error}</p>}
          <label htmlFor="login-identifier">Username or email</label>
          <input id="login-identifier" name="username" autoComplete="username"
            autoCapitalize="none" spellCheck={false} required
            value={identifier} onChange={event => setIdentifier(event.target.value)} />
          <label htmlFor="login-password">Password</label>
          <input id="login-password" name="password" type="password" autoComplete="current-password"
            required value={password} onChange={event => setPassword(event.target.value)} />
          <button className="btn-primary" disabled={loading}>
            {loading ? 'Signing in…' : 'Sign in'} <ArrowRight size={17} aria-hidden="true" />
          </button>
        </form>

        {loading && <p role="status" className="login-description">The first sign-in after a break can take up to two minutes.</p>}
        {!loading && <Link className="login-alternate" to={admin ? '/login' : '/admin'}>
          {admin ? 'Staff sign-in' : 'Administrator sign-in'}
        </Link>}
      </section>
    </main>
  );
}

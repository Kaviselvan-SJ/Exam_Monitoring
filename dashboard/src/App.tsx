import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Link, useLocation, matchPath } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Login } from './pages/Login';
import { Labs } from './pages/Labs';
import { fetchStaffIdentity, type StaffIdentity } from './api/client';
import { SessionList } from './pages/SessionList';
import { CreateSession } from './pages/CreateSession';
import { SessionDetails } from './pages/SessionDetails';
import { StudentTimeline } from './pages/StudentTimeline';
import { StudentAnalysis } from './pages/StudentAnalysis';
import { LLMReviewPage } from './pages/LLMReviewPage';
import { Reports } from './pages/Reports';
import { AdminDashboard } from './pages/AdminDashboard';

// Expiry is only a shortcut back to sign-in. Only server responses supply identity and role.
function savedSession() {
  const token = localStorage.getItem('staff_token');
  if (!token) return null;
  try {
    const payload = token.split('.')[0].replace(/-/g, '+').replace(/_/g, '/');
    const { exp } = JSON.parse(atob(payload));
    if (Number.isFinite(exp) && exp * 1000 > Date.now()) return { token, identity: null };
  } catch {
    // Ignore invalid or obsolete saved sessions.
  }
  return null;
}

const MainLayout: React.FC = () => {
  const { pathname } = useLocation();
  const adminEntry = Boolean(matchPath('/admin', pathname));
  const staffEntry = Boolean(matchPath('/login', pathname));
  const [session, setSession] = useState<{ token: string; identity: StaffIdentity | null } | null>(savedSession);
  const [failed, setFailed] = useState(false);
  const token = session?.token;
  const identity = session?.identity ?? null;
  useEffect(() => {
    function syncToken() {
      setFailed(false);
      setSession(savedSession());
    }
    function onStorage(event: StorageEvent) {
      if (event.storageArea === localStorage && (event.key === 'staff_token' || event.key === null)) syncToken();
    }
    window.addEventListener('storage', onStorage);
    window.addEventListener('staff-session-ended', syncToken);
    return () => {
      window.removeEventListener('storage', onStorage);
      window.removeEventListener('staff-session-ended', syncToken);
    };
  }, []);
  useEffect(() => {
    if (!token || identity || failed) return;
    const controller = new AbortController();
    fetchStaffIdentity(controller.signal).then(user => {
      if (!controller.signal.aborted && localStorage.getItem('staff_token') === token) {
        setSession({ token, identity: user });
      }
    }).catch(() => {
      if (!controller.signal.aborted && localStorage.getItem('staff_token') === token) setFailed(true);
    });
    return () => controller.abort();
  }, [token, identity, failed]);

  if (!identity && (adminEntry || staffEntry)) {
    return <Login key={adminEntry ? 'admin' : 'staff'} admin={adminEntry} onSignIn={next => {
      setFailed(false);
      setSession(next);
    }} />;
  }
  if (!token) return <Navigate to="/login" replace />;
  const admin = identity?.role === 'ADMIN';
  if (staffEntry) return <Navigate to={admin ? '/admin' : '/dashboard'} replace />;

  return (
    <div key={token} style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--bg-main)' }}>
      <Navbar actor={identity} />
      <div className="workspace-layout">
        <Sidebar admin={admin} onSignOut={() => setSession(null)} />
        <main className="workspace-main">
          {failed && <div className="glass-card" role="alert">
            Account details are unavailable. <button className="btn-secondary" onClick={() => setFailed(false)}>Retry</button>
          </div>}
          <Routes>
            <Route path="/dashboard" element={<SessionList overview />} />
            <Route path="/sessions" element={<SessionList />} />
            <Route path="/sessions/create" element={<CreateSession />} />
            <Route path="/sessions/:sessionId" element={<SessionDetails key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/timeline" element={<StudentTimeline key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/analysis" element={<StudentAnalysis key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/llm-review" element={<LLMReviewPage key={pathname} />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/labs" element={!identity ? <h1>Laboratories</h1> : admin ? <Labs /> : <Navigate to="/dashboard" replace />} />
            <Route path="/admin" element={admin ? <AdminDashboard /> : (
              <section className="glass-card workspace-gate">
                <h1>Administrator access required</h1>
                <p>Sign out of your staff account to open the administrator sign-in.</p>
                <Link className="btn-secondary" to="/dashboard">Return to monitoring overview</Link>
              </section>
            )} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <Router>
      <MainLayout />
    </Router>
  );
};

export default App;

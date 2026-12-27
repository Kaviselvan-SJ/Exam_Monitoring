import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { BrowserRouter as Router, Routes, Route, Navigate, Link, useLocation, matchPath } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Login } from './pages/Login';
import { Labs } from './pages/Labs';
import { fetchStaffIdentity } from './api/client';
import { SessionList } from './pages/SessionList';
import { CreateSession } from './pages/CreateSession';
import { SessionDetails } from './pages/SessionDetails';
import { StudentTimeline } from './pages/StudentTimeline';
import { StudentAnalysis } from './pages/StudentAnalysis';
import { LLMReviewPage } from './pages/LLMReviewPage';
import { Reports } from './pages/Reports';
import { AdminDashboard } from './pages/AdminDashboard';

const MainLayout: React.FC = () => {
  const { pathname } = useLocation();
  const adminEntry = Boolean(matchPath('/admin', pathname));
  const staffEntry = Boolean(matchPath('/login', pathname));
  const [identity, setIdentity] = useState<Awaited<ReturnType<typeof fetchStaffIdentity>> | null>(null);
  const [state, setState] = useState('loading');
  const [checkedToken, setCheckedToken] = useState<string | null>(null);
  const [attempt, retry] = useState(0);
  const [token, setToken] = useState(() => localStorage.getItem('staff_token'));
  useEffect(() => {
    function syncToken(event: StorageEvent) {
      if (event.storageArea === localStorage && (event.key === 'staff_token' || event.key === null)) {
        setToken(localStorage.getItem('staff_token'));
      }
    }
    window.addEventListener('storage', syncToken);
    return () => window.removeEventListener('storage', syncToken);
  }, []);
  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    fetchStaffIdentity(controller.signal).then(user => {
      if (!controller.signal.aborted) { setIdentity(user); setState('ready'); setCheckedToken(token); }
    }).catch(error => {
      if (controller.signal.aborted) return;
      const unauthorized = axios.isAxiosError(error) && error.response?.status === 401;
      if (unauthorized && localStorage.getItem('staff_token') === token) {
        localStorage.removeItem('staff_token');
        localStorage.removeItem('staff_user');
        setToken(null);
      }
      setState(unauthorized ? 'unauthorized' : 'error');
      setCheckedToken(token);
    });
    return () => controller.abort();
  }, [token, attempt]);
  if (!token || (checkedToken === token && state === 'unauthorized')) {
    if (adminEntry || staffEntry) return <Login key={adminEntry ? 'admin' : 'staff'} admin={adminEntry} onSignIn={setToken} />;
    return <Navigate to="/login" replace />;
  }
  if (checkedToken !== token || state === 'loading') return <main className="workspace-gate" role="status">Verifying account…</main>;
  if (state === 'error') return <main className="workspace-gate" role="alert">
    Account access could not be verified. <button className="btn-secondary" onClick={() => {
      setState('loading');
      retry(value => value + 1);
    }}>Retry</button>
  </main>;
  const admin = identity?.role === 'ADMIN';
  if (staffEntry) return <Navigate to={admin ? '/admin' : '/dashboard'} replace />;

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--bg-main)' }}>
      <Navbar actor={identity!} />
      <div className="workspace-layout">
        <Sidebar admin={admin} onSignOut={() => setToken(null)} />
        <main className="workspace-main">
          <Routes>
            <Route path="/dashboard" element={<SessionList overview />} />
            <Route path="/sessions" element={<SessionList />} />
            <Route path="/sessions/create" element={<CreateSession />} />
            <Route path="/sessions/:sessionId" element={<SessionDetails key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/timeline" element={<StudentTimeline key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/analysis" element={<StudentAnalysis key={pathname} />} />
            <Route path="/sessions/:sessionId/students/:studentId/llm-review" element={<LLMReviewPage key={pathname} />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/labs" element={admin ? <Labs /> : <Navigate to="/dashboard" replace />} />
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

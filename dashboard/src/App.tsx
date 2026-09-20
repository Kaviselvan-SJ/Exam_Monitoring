import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Login } from './pages/Login';
import { DashboardOverview } from './pages/DashboardOverview';
import { SessionList } from './pages/SessionList';
import { CreateSession } from './pages/CreateSession';
import { SessionDetails } from './pages/SessionDetails';
import { StudentTimeline } from './pages/StudentTimeline';
import { StudentAnalysis } from './pages/StudentAnalysis';
import { LLMReviewPage } from './pages/LLMReviewPage';
import { Reports } from './pages/Reports';
import { AdminDashboard } from './pages/AdminDashboard';

const MainLayout: React.FC = () => {
  const location = useLocation();
  const isLoginPage = location.pathname === '/login';

  if (isLoginPage) {
    return <Login />;
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--bg-main)' }}>
      <Navbar />
      <div style={{ display: 'flex', flex: 1 }}>
        <Sidebar />
        <main style={{ flex: 1, padding: '32px', maxWidth: '1400px', margin: '0 auto', width: '100%' }}>
          <Routes>
            <Route path="/dashboard" element={<DashboardOverview />} />
            <Route path="/sessions" element={<SessionList />} />
            <Route path="/sessions/create" element={<CreateSession />} />
            <Route path="/sessions/:sessionId" element={<SessionDetails />} />
            <Route path="/sessions/:sessionId/students/:studentId/timeline" element={<StudentTimeline />} />
            <Route path="/sessions/:sessionId/students/:studentId/analysis" element={<StudentAnalysis />} />
            <Route path="/sessions/:sessionId/students/:studentId/llm-review" element={<LLMReviewPage />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/admin" element={<AdminDashboard />} />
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
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/*" element={<MainLayout />} />
      </Routes>
    </Router>
  );
};

export default App;

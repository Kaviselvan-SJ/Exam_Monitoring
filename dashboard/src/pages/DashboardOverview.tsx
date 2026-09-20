import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, PlusCircle, Users, ShieldAlert, CheckCircle2, ArrowRight, RefreshCw, Activity, FileSpreadsheet } from 'lucide-react';
import { ExamSession } from '../types';
import { fetchExamSessions } from '../api/client';

export const DashboardOverview: React.FC = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<ExamSession[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  const loadData = async () => {
    setLoading(true);
    const data = await fetchExamSessions();
    setSessions(data);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 10000);
    return () => clearInterval(interval);
  }, []);

  const totalSessions = sessions.length;
  const activeSessions = sessions.filter((s) => s.status === 'ACTIVE').length;
  const totalStudents = sessions.reduce((acc, s) => acc + (s.total_students || 0), 0);
  const totalRequiresReview = sessions.reduce((acc, s) => acc + (s.requires_review || 0), 0);
  const totalHighRisk = sessions.reduce((acc, s) => acc + (s.high_risk_signals || 0), 0);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.7rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Academic Integrity Oversight
          </h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Faculty Proctored Examination Monitoring Portal | Real-time Behavioral Telemetry
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button className="btn-secondary" onClick={loadData} style={{ padding: '9px 14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh
          </button>
          <button className="btn-primary" onClick={() => navigate('/sessions/create')} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={16} /> Create Exam Session
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
        <div className="glass-card" style={{ padding: '20px', borderLeft: '4px solid #6366F1' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Total Exam Sessions</span>
          <div style={{ fontSize: '1.8rem', fontWeight: 900, color: '#FFF', marginTop: '4px' }}>{totalSessions}</div>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderLeft: '4px solid #10B981' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Active Exam Windows</span>
          <div style={{ fontSize: '1.8rem', fontWeight: 900, color: '#34D399', marginTop: '4px' }}>{activeSessions}</div>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderLeft: '4px solid #3B82F6' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Total Candidates</span>
          <div style={{ fontSize: '1.8rem', fontWeight: 900, color: '#60A5FA', marginTop: '4px' }}>{totalStudents}</div>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderLeft: '4px solid #F59E0B' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Requires Review</span>
          <div style={{ fontSize: '1.8rem', fontWeight: 900, color: '#FBBF24', marginTop: '4px' }}>{totalRequiresReview}</div>
        </div>

        <div className="glass-card" style={{ padding: '20px', borderLeft: '4px solid #EF4444' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>High Risk Signals</span>
          <div style={{ fontSize: '1.8rem', fontWeight: 900, color: '#F87171', marginTop: '4px' }}>{totalHighRisk}</div>
        </div>
      </div>

      {/* Quick Action Navigation */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
        <div
          className="glass-card"
          onClick={() => navigate('/sessions/create')}
          style={{ padding: '20px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '16px', transition: 'all 0.2s ease' }}
        >
          <div style={{ padding: '12px', background: 'rgba(99, 102, 241, 0.15)', borderRadius: '10px' }}>
            <PlusCircle color="#818CF8" size={24} />
          </div>
          <div>
            <h4 style={{ fontSize: '0.98rem', fontWeight: 800, color: '#FFF' }}>Create Examination Session</h4>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>Publish a new scheduled monitoring window</p>
          </div>
        </div>

        <div
          className="glass-card"
          onClick={() => navigate('/sessions')}
          style={{ padding: '20px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '16px', transition: 'all 0.2s ease' }}
        >
          <div style={{ padding: '12px', background: 'rgba(16, 185, 129, 0.15)', borderRadius: '10px' }}>
            <Calendar color="#34D399" size={24} />
          </div>
          <div>
            <h4 style={{ fontSize: '0.98rem', fontWeight: 800, color: '#FFF' }}>View All Exam Sessions</h4>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>Inspect active, upcoming, and completed exams</p>
          </div>
        </div>

        <div
          className="glass-card"
          onClick={() => navigate('/reports')}
          style={{ padding: '20px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '16px', transition: 'all 0.2s ease' }}
        >
          <div style={{ padding: '12px', background: 'rgba(59, 130, 246, 0.15)', borderRadius: '10px' }}>
            <FileSpreadsheet color="#60A5FA" size={24} />
          </div>
          <div>
            <h4 style={{ fontSize: '0.98rem', fontWeight: 800, color: '#FFF' }}>Export Compliance Audit Reports</h4>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>Download JSON/CSV audit logs per session</p>
          </div>
        </div>
      </div>

      {/* Active Examination Sessions Table */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Active & Scheduled Examination Sessions ({sessions.length})
        </h3>

        {loading ? (
          <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>Loading sessions...</div>
        ) : sessions.length === 0 ? (
          <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
            No examination sessions in database. Click <strong>"Create Exam Session"</strong> to begin.
          </div>
        ) : (
          <div className="glass-card" style={{ overflowX: 'auto', borderRadius: '12px' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ background: 'rgba(255,255,255,0.03)', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                  <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>SESSION NAME / CODE</th>
                  <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>EXAM WINDOW (IST)</th>
                  <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>ACTIVE STUDENTS</th>
                  <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>STATUS</th>
                  <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'right' }}>ACTION</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((sess) => (
                  <tr key={sess.session_id} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                    <td style={{ padding: '14px 18px' }}>
                      <div style={{ fontWeight: 800, color: '#FFF' }}>{sess.session_name}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'monospace' }}>{sess.session_code}</div>
                    </td>
                    <td style={{ padding: '14px 18px', color: 'var(--text-secondary)' }}>
                      {sess.start_time_ist} – {sess.end_time_ist}
                    </td>
                    <td style={{ padding: '14px 18px', textAlign: 'center', fontWeight: 800, color: '#34D399' }}>
                      {sess.active_students} / {sess.total_students}
                    </td>
                    <td style={{ padding: '14px 18px' }}>
                      <span style={{ padding: '4px 10px', borderRadius: '12px', background: sess.status === 'ACTIVE' ? 'rgba(16,185,129,0.15)' : 'rgba(148,163,184,0.15)', color: sess.status === 'ACTIVE' ? '#34D399' : '#94A3B8', fontSize: '0.75rem', fontWeight: 800 }}>
                        {sess.status}
                      </span>
                    </td>
                    <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                      <button
                        className="btn-secondary"
                        onClick={() => navigate(`/sessions/${sess.session_id}`)}
                        style={{ padding: '5px 12px', fontSize: '0.75rem', display: 'inline-flex', alignItems: 'center', gap: '4px' }}
                      >
                        Inspect Session <ArrowRight size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PlusCircle, Calendar, Users, ShieldAlert, ArrowRight, RefreshCw, Trash2, AlertTriangle } from 'lucide-react';
import { ExamSession } from '../types';
import { fetchExamSessions, deleteExamSession } from '../api/client';

export const SessionList: React.FC = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<ExamSession[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [activeTab, setActiveTab] = useState<'ALL' | 'ACTIVE' | 'UPCOMING' | 'ENDED'>('ALL');
  const [sessionToDelete, setSessionToDelete] = useState<ExamSession | null>(null);
  const [deleting, setDeleting] = useState<boolean>(false);

  const loadSessions = async () => {
    setLoading(true);
    const filter = activeTab === 'ALL' ? undefined : activeTab;
    const data = await fetchExamSessions(filter);
    setSessions(data);
    setLoading(false);
  };

  useEffect(() => {
    loadSessions();
    const interval = setInterval(loadSessions, 10000);
    return () => clearInterval(interval);
  }, [activeTab]);

  const handleDelete = async () => {
    if (!sessionToDelete) return;
    setDeleting(true);
    try {
      const ok = await deleteExamSession(sessionToDelete.session_id);
      if (ok) {
        setSessionToDelete(null);
        await loadSessions();
      } else {
        alert('Failed to delete examination session.');
      }
    } catch (err) {
      alert('Error deleting session.');
    } finally {
      setDeleting(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'ACTIVE':
        return <span style={{ padding: '4px 10px', borderRadius: '12px', background: 'rgba(16, 185, 129, 0.15)', color: '#34D399', fontSize: '0.75rem', fontWeight: 800, border: '1px solid rgba(16, 185, 129, 0.3)' }}>ACTIVE</span>;
      case 'UPCOMING':
        return <span style={{ padding: '4px 10px', borderRadius: '12px', background: 'rgba(59, 130, 246, 0.15)', color: '#60A5FA', fontSize: '0.75rem', fontWeight: 800, border: '1px solid rgba(59, 130, 246, 0.3)' }}>UPCOMING</span>;
      case 'ENDED':
        return <span style={{ padding: '4px 10px', borderRadius: '12px', background: 'rgba(148, 163, 184, 0.15)', color: '#94A3B8', fontSize: '0.75rem', fontWeight: 800, border: '1px solid rgba(148, 163, 184, 0.3)' }}>ENDED</span>;
      default:
        return <span style={{ padding: '4px 10px', borderRadius: '12px', background: 'rgba(148, 163, 184, 0.15)', color: '#94A3B8', fontSize: '0.75rem', fontWeight: 800 }}>{status}</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Action Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Faculty Examination Sessions
          </h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Manage exam windows, monitor active candidates, and audit risk telemetry per session.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button className="btn-secondary" onClick={loadSessions} style={{ padding: '9px 14px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh
          </button>
          <button className="btn-primary" onClick={() => navigate('/sessions/create')} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={16} /> Create Exam Session
          </button>
        </div>
      </div>

      {/* Status Sub-Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '12px' }}>
        {(['ALL', 'ACTIVE', 'UPCOMING', 'ENDED'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: '8px 16px',
              borderRadius: '6px',
              fontSize: '0.82rem',
              fontWeight: 700,
              border: 'none',
              cursor: 'pointer',
              background: activeTab === tab ? 'rgba(99, 102, 241, 0.25)' : 'transparent',
              color: activeTab === tab ? '#FFF' : 'var(--text-secondary)',
              borderBottom: activeTab === tab ? '2px solid #6366F1' : '2px solid transparent',
            }}
          >
            {tab} SESSIONS
          </button>
        ))}
      </div>

      {/* Sessions Table or Empty State */}
      {loading ? (
        <div style={{ padding: '60px', textAlign: 'center', color: 'var(--text-muted)' }}>Loading examination sessions...</div>
      ) : sessions.length === 0 ? (
        <div className="glass-card" style={{ padding: '60px 24px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
          <Calendar size={48} color="var(--text-muted)" />
          <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            No examination sessions created yet.
          </h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', maxWidth: '400px', margin: '0 auto' }}>
            Create your first examination session to begin monitoring candidate activity.
          </p>
          <button className="btn-primary" onClick={() => navigate('/sessions/create')} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={16} /> Create Exam Session
          </button>
        </div>
      ) : (
        <div className="glass-card" style={{ overflowX: 'auto', borderRadius: '12px' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ background: 'rgba(255,255,255,0.03)', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>SESSION NAME / CODE</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>EXAM TYPE</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>SCHEDULED WINDOW (IST)</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>CANDIDATES</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>ACTIVE</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>REVIEW REQ.</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>HIGH RISK</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>STATUS</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'right' }}>ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((sess) => (
                <tr
                  key={sess.session_id}
                  style={{ borderBottom: '1px solid rgba(255,255,255,0.04)', cursor: 'pointer' }}
                  onClick={() => navigate(`/sessions/${sess.session_id}`)}
                >
                  <td style={{ padding: '16px 18px' }}>
                    <div style={{ fontWeight: 800, color: 'var(--text-primary)', fontSize: '0.95rem' }}>{sess.session_name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'monospace' }}>Code: {sess.session_code}</div>
                  </td>
                  <td style={{ padding: '16px 18px', color: 'var(--text-secondary)' }}>{sess.exam_type}</td>
                  <td style={{ padding: '16px 18px' }}>
                    <div style={{ color: '#FFF', fontWeight: 600 }}>{sess.start_date}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{sess.start_time} – {sess.end_time} IST</div>
                  </td>
                  <td style={{ padding: '16px 18px', textAlign: 'center', fontWeight: 700, color: '#FFF' }}>{sess.total_students}</td>
                  <td style={{ padding: '16px 18px', textAlign: 'center', fontWeight: 700, color: '#34D399' }}>{sess.active_students}</td>
                  <td style={{ padding: '16px 18px', textAlign: 'center', fontWeight: 700, color: '#FBBF24' }}>{sess.requires_review}</td>
                  <td style={{ padding: '16px 18px', textAlign: 'center', fontWeight: 700, color: '#F87171' }}>{sess.high_risk_signals}</td>

                  <td style={{ padding: '16px 18px' }}>{getStatusBadge(sess.status)}</td>
                  <td style={{ padding: '16px 18px', textAlign: 'right' }}>
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                      <button
                        className="btn-secondary"
                        onClick={(e) => {
                          e.stopPropagation();
                          navigate(`/sessions/${sess.session_id}`);
                        }}
                        style={{ padding: '6px 12px', fontSize: '0.75rem', display: 'inline-flex', alignItems: 'center', gap: '4px' }}
                      >
                        Inspect <ArrowRight size={14} />
                      </button>
                      <button
                        className="btn-secondary"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSessionToDelete(sess);
                        }}
                        style={{ padding: '6px 10px', fontSize: '0.75rem', color: '#F87171', border: '1px solid rgba(248, 113, 113, 0.3)', display: 'inline-flex', alignItems: 'center', gap: '4px' }}
                        title="Delete Examination Session"
                      >
                        <Trash2 size={14} /> Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {sessionToDelete && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '20px' }}>
          <div className="glass-card" style={{ maxWidth: '480px', width: '100%', padding: '28px', border: '1px solid rgba(239, 68, 68, 0.4)' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#F87171', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <AlertTriangle size={20} /> Delete Examination Session?
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', margin: '16px 0', lineHeight: 1.5 }}>
              Are you sure you want to permanently delete <strong>{sessionToDelete.session_name}</strong> (Code: <code>{sessionToDelete.session_code}</code>)?
            </p>
            <p style={{ fontSize: '0.8rem', color: '#F87171', background: 'rgba(239, 68, 68, 0.1)', padding: '10px 12px', borderRadius: '6px' }}>
              ⚠️ Warning: This will delete all candidate monitoring data, timeline events, and audit logs associated with this session. This action cannot be undone.
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '20px' }}>
              <button className="btn-secondary" onClick={() => setSessionToDelete(null)} disabled={deleting}>
                Cancel
              </button>
              <button
                className="btn-primary"
                onClick={handleDelete}
                disabled={deleting}
                style={{ background: 'linear-gradient(135deg, #EF4444, #DC2626)' }}
              >
                {deleting ? 'Deleting...' : 'Confirm & Delete Exam'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

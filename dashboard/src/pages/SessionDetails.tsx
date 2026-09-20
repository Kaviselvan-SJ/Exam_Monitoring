import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, ShieldAlert, CheckCircle2, AlertTriangle, Download, FileText, Power, RefreshCw, Filter, Search, Trash2 } from 'lucide-react';
import { ExamSession, StudentExamSession } from '../types';
import { fetchExamSessionById, fetchSessionStudents, forceEndExamSession, exportSessionReport, deleteExamSession } from '../api/client';

export const SessionDetails: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  const [session, setSession] = useState<ExamSession | null>(null);
  const [students, setStudents] = useState<StudentExamSession[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [showEndModal, setShowEndModal] = useState<boolean>(false);
  const [showDeleteModal, setShowDeleteModal] = useState<boolean>(false);
  const [ending, setEnding] = useState<boolean>(false);
  const [deleting, setDeleting] = useState<boolean>(false);

  const [searchQuery, setSearchQuery] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [riskFilter, setRiskFilter] = useState<string>('ALL');

  const loadData = async () => {
    if (!sessionId) return;
    setLoading(true);
    const sess = await fetchExamSessionById(sessionId);
    setSession(sess);
    const studList = await fetchSessionStudents(sessionId);
    setStudents(studList);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 8000);
    return () => clearInterval(interval);
  }, [sessionId]);

  if (!session && !loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
        <h2>Examination Session Not Found</h2>
        <button className="btn-secondary" onClick={() => navigate('/sessions')} style={{ marginTop: '16px' }}>
          Back to Sessions
        </button>
      </div>
    );
  }

  const handleForceEnd = async () => {
    if (!sessionId) return;
    setEnding(true);
    try {
      const updated = await forceEndExamSession(sessionId, 'FACULTY_TERMINATED');
      setSession(updated);
      setShowEndModal(false);
      await loadData();
    } catch (err) {
      alert('Failed to terminate examination session.');
    } finally {
      setEnding(false);
    }

  };

  const handleDelete = async () => {
    if (!sessionId) return;
    setDeleting(true);
    try {
      const ok = await deleteExamSession(sessionId);
      if (ok) {
        setShowDeleteModal(false);
        navigate('/sessions');
      } else {
        alert('Failed to delete examination session.');
      }
    } catch (err) {
      alert('Error deleting session.');
    } finally {
      setDeleting(false);
    }
  };

  const filteredStudents = students.filter((s) => {
    const matchesSearch =
      s.roll_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'ALL' || s.monitoring_status === statusFilter;
    const matchesRisk = riskFilter === 'ALL' || s.risk_level === riskFilter;
    return matchesSearch && matchesStatus && matchesRisk;
  });

  const getMonitoringBadge = (status: string) => {
    switch (status) {
      case 'MONITORING':
        return <span style={{ padding: '3px 8px', borderRadius: '10px', background: 'rgba(16, 185, 129, 0.15)', color: '#34D399', fontSize: '0.72rem', fontWeight: 800 }}>MONITORING ACTIVE</span>;
      case 'DISCONNECTED':
        return <span style={{ padding: '3px 8px', borderRadius: '10px', background: 'rgba(245, 158, 11, 0.15)', color: '#FBBF24', fontSize: '0.72rem', fontWeight: 800 }}>DISCONNECTED</span>;
      case 'SESSION_ENDED':
        return <span style={{ padding: '3px 8px', borderRadius: '10px', background: 'rgba(148, 163, 184, 0.15)', color: '#94A3B8', fontSize: '0.72rem', fontWeight: 800 }}>SESSION ENDED</span>;
      default:
        return <span style={{ padding: '3px 8px', borderRadius: '10px', background: 'rgba(148, 163, 184, 0.15)', color: '#94A3B8', fontSize: '0.72rem', fontWeight: 800 }}>{status}</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <button className="btn-secondary" onClick={() => navigate('/sessions')} style={{ padding: '8px 12px' }}>
            <ArrowLeft size={16} /> Back to Sessions
          </button>
          <div>
            <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              {session?.session_name}
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Code: <strong style={{ color: '#FFF', fontFamily: 'monospace' }}>{session?.session_code}</strong> | Type: {session?.exam_type} | Timezone: {session?.timezone}
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <button className="btn-secondary" onClick={loadData} disabled={loading} style={{ padding: '8px 12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> {loading ? 'Refreshing...' : 'Refresh Data'}
          </button>
          <button className="btn-secondary" onClick={() => exportSessionReport(sessionId!, 'json')} style={{ padding: '8px 12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Download size={14} /> Export JSON
          </button>

          <button className="btn-secondary" onClick={() => exportSessionReport(sessionId!, 'csv')} style={{ padding: '8px 12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <FileText size={14} /> Export CSV
          </button>
          {session?.status === 'ACTIVE' && (
            <button
              className="btn-primary"
              onClick={() => setShowEndModal(true)}
              style={{ background: 'linear-gradient(135deg, #EF4444, #DC2626)', display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Power size={16} /> End Exam Early
            </button>
          )}
          <button
            className="btn-secondary"
            onClick={() => setShowDeleteModal(true)}
            style={{ color: '#F87171', border: '1px solid rgba(248, 113, 113, 0.4)', padding: '8px 12px', display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <Trash2 size={16} /> Delete Exam Session
          </button>
        </div>
      </div>

      {/* Session Metadata Banner */}
      <div className="glass-card" style={{ padding: '20px', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
        <div>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Scheduled Window (IST)</span>
          <p style={{ fontSize: '0.9rem', fontWeight: 700, color: '#FFF', marginTop: '4px' }}>
            {session?.start_time_ist} – {session?.end_time_ist}
          </p>
        </div>
        <div>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Session Status</span>
          <p style={{ fontSize: '0.9rem', fontWeight: 800, color: session?.status === 'ACTIVE' ? '#34D399' : '#94A3B8', marginTop: '4px' }}>
            {session?.status}
          </p>
        </div>
        <div>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Active Candidates</span>
          <p style={{ fontSize: '1.2rem', fontWeight: 800, color: '#34D399', marginTop: '2px' }}>
            {session?.active_students} / {session?.total_students}
          </p>
        </div>
        <div>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Requires Review</span>
          <p style={{ fontSize: '1.2rem', fontWeight: 800, color: '#FBBF24', marginTop: '2px' }}>
            {session?.requires_review}
          </p>
        </div>
        <div>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>High Risk Signals</span>
          <p style={{ fontSize: '1.2rem', fontWeight: 800, color: '#F87171', marginTop: '2px' }}>
            {session?.high_risk_signals}
          </p>
        </div>
      </div>

      {/* Student List Filtering Controls */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Enrolled Candidates ({filteredStudents.length})
        </h3>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative' }}>
            <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input
              type="text"
              placeholder="Search Roll Number or Name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ padding: '8px 12px 8px 36px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF', fontSize: '0.85rem' }}
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            style={{ padding: '8px 12px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF', fontSize: '0.85rem', cursor: 'pointer' }}
          >
            <option value="ALL" style={{ background: '#1E293B', color: '#FFF' }}>All Monitoring States</option>
            <option value="MONITORING" style={{ background: '#1E293B', color: '#FFF' }}>MONITORING</option>
            <option value="DISCONNECTED" style={{ background: '#1E293B', color: '#FFF' }}>DISCONNECTED</option>
            <option value="SESSION_ENDED" style={{ background: '#1E293B', color: '#FFF' }}>SESSION ENDED</option>
          </select>

        </div>
      </div>

      {/* Student Monitoring Table */}
      {filteredStudents.length === 0 ? (
        <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
          No student monitoring records found matching current filters.
        </div>
      ) : (
        <div className="glass-card" style={{ overflowX: 'auto', borderRadius: '12px' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
            <thead>
              <tr style={{ background: 'rgba(255,255,255,0.03)', borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>ROLL NUMBER</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>CANDIDATE NAME</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>MONITORING STATUS</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>EVENTS</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'center' }}>RISK SCORE</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700 }}>REVIEW STATUS</th>
                <th style={{ padding: '14px 18px', color: 'var(--text-muted)', fontWeight: 700, textAlign: 'right' }}>AUDIT ACTIONS</th>
              </tr>
            </thead>
            <tbody>
              {filteredStudents.map((s) => (
                <tr key={s.student_id} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                  <td style={{ padding: '14px 18px', fontFamily: 'monospace', fontWeight: 700, color: '#FFF' }}>{s.roll_number}</td>
                  <td style={{ padding: '14px 18px', color: 'var(--text-primary)', fontWeight: 600 }}>{s.name}</td>
                  <td style={{ padding: '14px 18px' }}>{getMonitoringBadge(s.monitoring_status)}</td>
                  <td style={{ padding: '14px 18px', textAlign: 'center', fontWeight: 700, color: '#FFF' }}>{s.events_count}</td>
                  <td style={{ padding: '14px 18px', textAlign: 'center' }}>
                    <span style={{ fontWeight: 800, color: s.risk_score >= 0.7 ? '#F87171' : s.risk_score >= 0.4 ? '#FBBF24' : '#34D399' }}>
                      {(s.risk_score * 100).toFixed(0)}%
                    </span>
                  </td>
                  <td style={{ padding: '14px 18px' }}>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: s.review_status === 'REVIEWED' ? '#34D399' : '#FBBF24' }}>
                      {s.review_status}
                    </span>
                  </td>
                  <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                      <button
                        className="btn-secondary"
                        onClick={() => navigate(`/sessions/${sessionId}/students/${s.student_id}/timeline`)}
                        style={{ padding: '5px 10px', fontSize: '0.75rem' }}
                      >
                        Timeline
                      </button>
                      <button
                        className="btn-secondary"
                        onClick={() => navigate(`/sessions/${sessionId}/students/${s.student_id}/analysis`)}
                        style={{ padding: '5px 10px', fontSize: '0.75rem' }}
                      >
                        Analysis
                      </button>
                      <button
                        className="btn-primary"
                        onClick={() => navigate(`/sessions/${sessionId}/students/${s.student_id}/llm-review`)}
                        style={{ padding: '5px 10px', fontSize: '0.75rem', background: 'linear-gradient(135deg, #8B5CF6, #6366F1)' }}
                      >
                        LLM Review
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Force End Confirmation Modal */}
      {showEndModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.75)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '20px' }}>
          <div className="glass-card" style={{ maxWidth: '500px', width: '100%', padding: '28px', border: '1px solid rgba(239, 68, 68, 0.4)' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#F87171', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <AlertTriangle size={20} /> End Examination Session?
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', margin: '16px 0', lineHeight: 1.5 }}>
              Are you sure you want to terminate <strong>{session?.session_name}</strong>? This action will immediately send an end signal to all connected student monitoring clients and conclude the exam. This action cannot be undone.
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '20px' }}>
              <button className="btn-secondary" onClick={() => setShowEndModal(false)} disabled={ending}>
                Cancel
              </button>
              <button
                className="btn-primary"
                onClick={handleForceEnd}
                disabled={ending}
                style={{ background: 'linear-gradient(135deg, #EF4444, #DC2626)' }}
              >
                {ending ? 'Terminating Session...' : 'Confirm & End Examination'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.8)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '20px' }}>
          <div className="glass-card" style={{ maxWidth: '500px', width: '100%', padding: '28px', border: '1px solid rgba(239, 68, 68, 0.4)' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#F87171', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <AlertTriangle size={20} /> Delete Examination Session?
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', margin: '16px 0', lineHeight: 1.5 }}>
              Are you sure you want to permanently delete <strong>{session?.session_name}</strong> (Code: <code>{session?.session_code}</code>)?
            </p>
            <p style={{ fontSize: '0.8rem', color: '#F87171', background: 'rgba(239, 68, 68, 0.1)', padding: '10px 12px', borderRadius: '6px' }}>
              ⚠️ Warning: This will delete all candidate monitoring data, timeline events, and audit logs associated with this session. This action cannot be undone.
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '20px' }}>
              <button className="btn-secondary" onClick={() => setShowDeleteModal(false)} disabled={deleting}>
                Cancel
              </button>
              <button
                className="btn-primary"
                onClick={handleDelete}
                disabled={deleting}
                style={{ background: 'linear-gradient(135deg, #EF4444, #DC2626)' }}
              >
                {deleting ? 'Deleting Session...' : 'Confirm & Delete Exam'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

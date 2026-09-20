import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Clock, Filter, Layers, Search, RefreshCw, AlertCircle } from 'lucide-react';
import { TelemetryEvent, StudentExamSession } from '../types';
import { fetchStudentTimeline, fetchStudentSessionDetails } from '../api/client';

export const StudentTimeline: React.FC = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const navigate = useNavigate();

  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [events, setEvents] = useState<TelemetryEvent[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [filterType, setFilterType] = useState<string>('ALL');

  const loadData = async () => {
    if (!sessionId || !studentId) return;
    setLoading(true);
    const sDetails = await fetchStudentSessionDetails(sessionId, studentId);
    setStudent(sDetails);
    const evts = await fetchStudentTimeline(sessionId, studentId);
    setEvents(evts);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, [sessionId, studentId]);

  const filteredEvents = events.filter((e) => {
    if (filterType === 'ALL') return true;
    if (filterType === 'CLIPBOARD') return e.event_type.includes('CLIPBOARD');
    if (filterType === 'WINDOW') return e.event_type.includes('WINDOW') || e.event_type.includes('FOCUS');
    if (filterType === 'FILE') return e.event_type.includes('FILE');
    if (filterType === 'SEARCH') return e.event_type.includes('SEARCH');
    if (filterType === 'AI') return e.event_type.includes('AI');
    return true;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <button className="btn-secondary" onClick={() => navigate(`/sessions/${sessionId}`)} style={{ padding: '8px 12px' }}>
            <ArrowLeft size={16} /> Back to Session Candidates
          </button>
          <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              Candidate Event Timeline
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Student: <strong style={{ color: '#FFF' }}>{student?.name || studentId}</strong> (Roll: {student?.roll_number}) | Session: {sessionId}
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button className="btn-secondary" onClick={loadData} style={{ padding: '8px 12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh Timeline
          </button>
        </div>
      </div>

      {/* Category Filter Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '12px', flexWrap: 'wrap' }}>
        {['ALL', 'CLIPBOARD', 'WINDOW', 'FILE', 'SEARCH', 'AI'].map((cat) => (
          <button
            key={cat}
            onClick={() => setFilterType(cat)}
            style={{
              padding: '6px 14px',
              borderRadius: '6px',
              fontSize: '0.8rem',
              fontWeight: 700,
              border: 'none',
              cursor: 'pointer',
              background: filterType === cat ? 'rgba(99, 102, 241, 0.25)' : 'rgba(255,255,255,0.04)',
              color: filterType === cat ? '#FFF' : 'var(--text-secondary)',
              borderBottom: filterType === cat ? '2px solid #6366F1' : '2px solid transparent',
            }}
          >
            {cat} ({cat === 'ALL' ? events.length : events.filter(e => e.event_type.includes(cat)).length})
          </button>
        ))}
      </div>

      {/* Event Stream */}
      {loading ? (
        <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>Loading event timeline...</div>
      ) : filteredEvents.length === 0 ? (
        <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
          <AlertCircle size={32} style={{ marginBottom: '12px' }} />
          <p>No telemetry events logged for this category.</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {filteredEvents.map((evt, idx) => (
            <div key={evt.event_id || idx} className="glass-card" style={{ padding: '16px 20px', display: 'flex', alignItems: 'flex-start', gap: '16px', borderLeft: '4px solid #6366F1' }}>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontFamily: 'monospace', minWidth: '160px' }}>
                <Clock size={12} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
                {new Date(evt.timestamp).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '4px' }}>
                  <span style={{ padding: '2px 8px', borderRadius: '4px', background: 'rgba(99, 102, 241, 0.15)', color: '#818CF8', fontSize: '0.72rem', fontWeight: 800 }}>
                    {evt.event_type}
                  </span>
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Source: {evt.source}</span>
                </div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontFamily: 'monospace', wordBreak: 'break-all' }}>
                  {JSON.stringify(evt.data)}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

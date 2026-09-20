import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, ShieldAlert, Cpu, BarChart2, CheckCircle2, AlertTriangle, Sparkles, RefreshCw } from 'lucide-react';
import { StudentExamSession } from '../types';
import { fetchStudentAnalysis, fetchStudentSessionDetails } from '../api/client';

export const StudentAnalysis: React.FC = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const navigate = useNavigate();

  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const loadData = async () => {
    if (!sessionId || !studentId) return;
    setLoading(true);
    const sDetails = await fetchStudentSessionDetails(sessionId, studentId);
    setStudent(sDetails);
    const res = await fetchStudentAnalysis(sessionId, studentId);
    setAnalysis(res);
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, [sessionId, studentId]);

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
              Behavioral Risk Analysis
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Candidate: <strong style={{ color: '#FFF' }}>{student?.name || studentId}</strong> (Roll: {student?.roll_number})
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            className="btn-secondary"
            onClick={loadData}
            disabled={loading}
            style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '9px 14px' }}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} /> {loading ? 'Refreshing...' : 'Refresh Data'}
          </button>
          <button
            className="btn-primary"
            onClick={() => navigate(`/sessions/${sessionId}/students/${studentId}/llm-review`)}
            style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'linear-gradient(135deg, #8B5CF6, #6366F1)' }}
          >
            <Sparkles size={16} /> Request AI-Assisted Review
          </button>
        </div>

      </div>

      {loading ? (
        <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>Extracting features and evaluating risk models...</div>
      ) : !analysis ? (
        <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
          No telemetry events recorded for feature extraction yet.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {/* Summary Cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '20px' }}>
            <div className="glass-card" style={{ padding: '24px', borderLeft: `4px solid ${analysis.risk_score >= 0.7 ? '#EF4444' : analysis.risk_score >= 0.4 ? '#F59E0B' : '#10B981'}` }}>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Calculated Risk Score</span>
              <div style={{ fontSize: '2rem', fontWeight: 900, color: '#FFF', marginTop: '4px' }}>
                {(analysis.risk_score * 100).toFixed(0)}%
              </div>
              <span style={{ fontSize: '0.8rem', fontWeight: 800, color: analysis.risk_score >= 0.7 ? '#F87171' : analysis.risk_score >= 0.4 ? '#FBBF24' : '#34D399' }}>
                Risk Level: {analysis.risk_level}
              </span>
            </div>

            <div className="glass-card" style={{ padding: '24px', borderLeft: '4px solid #8B5CF6' }}>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>ML Predicted Label</span>
              <div style={{ fontSize: '1.4rem', fontWeight: 800, color: '#FFF', marginTop: '8px' }}>
                {analysis.ml_predicted_label || 'NORMAL'}
              </div>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Inference engine score: {analysis.ml_anomaly_score ? analysis.ml_anomaly_score.toFixed(3) : 'N/A'}</span>
            </div>

            <div className="glass-card" style={{ padding: '24px', borderLeft: '4px solid #3B82F6' }}>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase' }}>Events Analyzed</span>
              <div style={{ fontSize: '2rem', fontWeight: 900, color: '#FFF', marginTop: '4px' }}>
                {analysis.total_events || student?.events_count || 0}
              </div>
              <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Raw telemetry log records</span>
            </div>
          </div>

          {/* Triggered Indicators */}
          <div className="glass-card" style={{ padding: '24px' }}>
            <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldAlert size={20} color="#FBBF24" /> Triggered Behavioral Risk Indicators ({analysis.indicators?.length || 0})
            </h3>
            {(!analysis.indicators || analysis.indicators.length === 0) ? (
              <p style={{ fontSize: '0.85rem', color: '#34D399', fontWeight: 600 }}>
                No behavioral anomaly indicators triggered during this examination session.
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {analysis.indicators.map((ind: any, i: number) => (
                  <div key={i} style={{ padding: '14px 18px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <span style={{ fontWeight: 800, color: '#FFF', fontSize: '0.9rem' }}>{ind.type}</span>
                      <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '4px' }}>{ind.description}</p>
                    </div>
                    <span style={{ padding: '4px 10px', borderRadius: '12px', background: ind.severity === 'HIGH' ? 'rgba(239,68,68,0.2)' : 'rgba(245,158,11,0.2)', color: ind.severity === 'HIGH' ? '#F87171' : '#FBBF24', fontSize: '0.75rem', fontWeight: 800 }}>
                      {ind.severity} SEVERITY
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Feature Vector Details */}
          {analysis.features && (
            <div className="glass-card" style={{ padding: '24px' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BarChart2 size={20} color="#6366F1" /> Extracted Feature Vector
              </h3>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
                {Object.entries(analysis.features).map(([key, val]) => (
                  <div key={key} style={{ padding: '12px 16px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'monospace' }}>{key}</div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#FFF', marginTop: '4px' }}>{String(val)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

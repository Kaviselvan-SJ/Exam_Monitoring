import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Sparkles,
  ShieldAlert,
  FileText,
  Send,
  Lock,
  BookOpen,
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Activity,
  Layers,
} from 'lucide-react';
import { LLMReviewResult, StudentExamSession, ReviewStatus, ExamSession } from '../types';
import {
  requestStudentLLMReview,
  fetchStudentSessionDetails,
  updateStudentReviewStatus,
  fetchExamSessionById,
} from '../api/client';

export const LLMReviewPage: React.FC = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const navigate = useNavigate();

  const [session, setSession] = useState<ExamSession | null>(null);
  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [review, setReview] = useState<LLMReviewResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [updating, setUpdating] = useState<boolean>(false);

  const [selectedStatus, setSelectedStatus] = useState<ReviewStatus>('REVIEWED');
  const [notes, setNotes] = useState<string>('');
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadData = async () => {
    if (!sessionId || !studentId) return;
    const [sessDetails, sDetails] = await Promise.all([
      fetchExamSessionById(sessionId),
      fetchStudentSessionDetails(sessionId, studentId),
    ]);
    setSession(sessDetails);
    setStudent(sDetails);
    if (sDetails?.review_status) {
      setSelectedStatus(sDetails.review_status);
    }
    if (sDetails?.review_notes) {
      setNotes(sDetails.review_notes);
    }
  };

  useEffect(() => {
    loadData();
  }, [sessionId, studentId]);

  const handleGenerateReview = async () => {
    if (!sessionId || !studentId) return;
    setLoading(true);
    setSuccessMsg(null);
    const res = await requestStudentLLMReview(sessionId, studentId);
    setReview(res);
    setLoading(false);
  };

  const handleSaveFacultyReview = async () => {
    if (!sessionId || !studentId) return;
    setUpdating(true);
    setSuccessMsg(null);
    const ok = await updateStudentReviewStatus(sessionId, studentId, selectedStatus, notes);
    if (ok) {
      setSuccessMsg('Faculty audit record updated successfully.');
      await loadData();
    } else {
      alert('Failed to update audit record.');
    }
    setUpdating(false);
  };

  const assignedQuestion = review?.exam_question || session?.exam_question;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '1100px', margin: '0 auto', paddingBottom: '40px' }}>
      {/* Header Navigation */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <button
            className="btn-secondary"
            onClick={() => navigate(`/sessions/${sessionId}`)}
            style={{ padding: '8px 14px', display: 'flex', alignItems: 'center', gap: '8px' }}
          >
            <ArrowLeft size={16} /> Back to Session Candidates
          </button>
          <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Sparkles size={22} color="#8B5CF6" /> AI-Assisted Behavioral Secondary Assessment
            </h1>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Candidate: <strong style={{ color: '#FFF' }}>{student?.name || studentId}</strong> (Roll: {student?.roll_number || 'N/A'}) | Session: {session?.session_name || sessionId}
            </p>
          </div>
        </div>

        <button
          className="btn-primary"
          onClick={handleGenerateReview}
          disabled={loading}
          style={{ background: 'linear-gradient(135deg, #8B5CF6, #6366F1)', display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 20px' }}
        >
          <Sparkles size={16} /> {loading ? 'Analyzing Telemetry Evidence...' : 'Generate AI Assessment'}
        </button>
      </div>

      {/* Decision Support Compliance Notice */}
      <div style={{ padding: '14px 20px', background: 'rgba(99, 102, 241, 0.08)', border: '1px solid rgba(99, 102, 241, 0.25)', borderRadius: '10px', display: 'flex', alignItems: 'center', gap: '14px' }}>
        <ShieldAlert size={22} color="#818CF8" style={{ flexShrink: 0 }} />
        <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          <strong style={{ color: '#FFF' }}>Faculty Decision Support Only:</strong> AI assessment results provide non-accusatory secondary evaluation grounded strictly in stored telemetry. System outputs must not serve as automated penalties. Official integrity resolutions remain with authorized faculty.
        </div>
      </div>

      {/* Grounding Context: Assigned Lab / Exam Question */}
      <div className="glass-card" style={{ padding: '20px 24px', borderLeft: '4px solid #3B82F6' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <BookOpen size={18} color="#38BDF8" />
          <h3 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#38BDF8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Assigned Exam / Lab Question Context
          </h3>
        </div>
        {assignedQuestion ? (
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '14px 18px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)', color: '#F1F5F9', fontSize: '0.92rem', lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
            {assignedQuestion}
          </div>
        ) : (
          <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', fontStyle: 'italic' }}>
            Standard examination session (no specific custom lab question configured).
          </div>
        )}
      </div>

      {/* Main Review Presentation */}
      {loading ? (
        <div className="glass-card" style={{ padding: '60px', textAlign: 'center', color: 'var(--text-muted)' }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
            <Activity size={32} color="#8B5CF6" className="animate-spin" />
            <div style={{ fontSize: '1rem', color: '#F8FAFC', fontWeight: 600 }}>Analyzing student telemetry timeline...</div>
            <div style={{ fontSize: '0.85rem' }}>Grounded in process lifecycle, window titles, URLs, clipboard interactions, and ML risk indicators.</div>
          </div>
        </div>
      ) : review ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Key Metrics / Evidence Summary Bar */}
          {review.evidence_summary && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '14px' }}>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Telemetry Events Analyzed</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: '#F8FAFC', marginTop: '4px' }}>
                  {review.evidence_summary.total_events_analyzed ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Blocked App Violations</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.blocked_application_violations || 0) > 0 ? '#EF4444' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.blocked_application_violations ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Blocked Web Violations</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.blocked_website_violations || 0) > 0 ? '#EF4444' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.blocked_website_violations ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Rule Violations</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.rules_triggered_count || 0) > 0 ? '#F59E0B' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.rules_triggered_count ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Model Confidence</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: '#8B5CF6', marginTop: '4px' }}>
                  {Math.round((review.confidence || 0.85) * 100)}%
                </div>
              </div>
            </div>
          )}

          {/* Assessment Output Card */}
          <div className="glass-card" style={{ padding: '24px', borderLeft: '4px solid #8B5CF6', display: 'flex', flexDirection: 'column', gap: '18px' }}>
            <div>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#A78BFA', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Objective Behavioral Assessment
              </span>
              <p style={{ fontSize: '0.96rem', color: '#FFF', marginTop: '8px', lineHeight: 1.6 }}>{review.assessment}</p>
            </div>

            {/* Observations & Potential Concerns */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div style={{ padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                  <Layers size={16} color="#60A5FA" />
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#60A5FA', textTransform: 'uppercase' }}>
                    Observed Behaviors
                  </span>
                </div>
                {review.observations && review.observations.length > 0 ? (
                  <ul style={{ paddingLeft: '18px', color: 'var(--text-secondary)', fontSize: '0.85rem', lineHeight: 1.5, display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {review.observations.map((obs, i) => (
                      <li key={i}>{obs}</li>
                    ))}
                  </ul>
                ) : (
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No anomalous behavioral patterns detected.</p>
                )}
              </div>

              <div style={{ padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                  <AlertTriangle size={16} color="#F87171" />
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#F87171', textTransform: 'uppercase' }}>
                    Potential Integrity Concerns
                  </span>
                </div>
                {review.potential_concerns && review.potential_concerns.length > 0 ? (
                  <ul style={{ paddingLeft: '18px', color: '#FCA5A5', fontSize: '0.85rem', lineHeight: 1.5, display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {review.potential_concerns.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                ) : (
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No integrity concerns identified.</p>
                )}
              </div>
            </div>

            {/* Plausible Benign Explanations & Uncertainty */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div style={{ padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                  <CheckCircle2 size={16} color="#34D399" />
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#34D399', textTransform: 'uppercase' }}>
                    Plausible Benign Explanations
                  </span>
                </div>
                <p style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  {Array.isArray(review.alternative_explanations)
                    ? review.alternative_explanations.join(' ')
                    : (review.alternative_explanations || 'None recorded.')}
                </p>
              </div>

              <div style={{ padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                  <HelpCircle size={16} color="#FBBF24" />
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#FBBF24', textTransform: 'uppercase' }}>
                    Limitations & Uncertainty
                  </span>
                </div>
                <p style={{ fontSize: '0.86rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  {Array.isArray(review.limitations) && review.limitations.length > 0
                    ? review.limitations.join(' ')
                    : (review.uncertainty || 'Proctor confirmation required.')}
                </p>
              </div>
            </div>

            {/* Recommended Proctor Action */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(255,255,255,0.03)', padding: '14px 20px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)', flexWrap: 'wrap', gap: '12px' }}>
              <div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Recommended Proctor Action</span>
                <div style={{ fontSize: '1rem', fontWeight: 800, color: '#38BDF8', marginTop: '2px' }}>{review.recommended_action}</div>
              </div>

              <div style={{ textAlign: 'right' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Assigned Model Confidence</span>
                <div style={{ fontSize: '1rem', fontWeight: 800, color: '#A78BFA', marginTop: '2px' }}>
                  {Math.round((review.confidence || 0.85) * 100)}% Confidence
                </div>
              </div>
            </div>
          </div>

          {/* Chronological Relevant Events Timeline (if available) */}
          {review.relevant_events && review.relevant_events.length > 0 && (
            <div className="glass-card" style={{ padding: '20px 24px' }}>
              <h3 style={{ fontSize: '0.95rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Clock size={16} color="#60A5FA" /> Key Correlated Telemetry Events
              </h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {review.relevant_events.map((ev, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '8px 12px', background: 'rgba(255,255,255,0.02)', borderRadius: '6px', fontSize: '0.82rem' }}>
                    <span style={{ color: 'var(--text-muted)', fontFamily: 'monospace' }}>{ev.timestamp ? ev.timestamp.substring(11, 19) : '--:--:--'}</span>
                    <span style={{ fontWeight: 600, color: '#FFF' }}>{ev.event}</span>
                    {ev.detail && <span style={{ color: 'var(--text-secondary)' }}>— {ev.detail}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Raw Evidence Payload Viewer */}
          <div className="glass-card" style={{ padding: '20px 24px' }}>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FileText size={16} color="#6366F1" /> Grounded Evidence Payload Evaluated
            </h3>
            <pre style={{ padding: '14px', background: 'rgba(0,0,0,0.4)', borderRadius: '8px', color: '#34D399', fontSize: '0.76rem', overflowX: 'auto', border: '1px solid rgba(255,255,255,0.06)' }}>
              {JSON.stringify(review.evidence, null, 2)}
            </pre>
          </div>
        </div>
      ) : (
        <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
          Click <strong style={{ color: '#FFF' }}>"Generate AI Assessment"</strong> above to request an evidence-backed secondary review for candidate {student?.name || studentId}.
        </div>
      )}

      {/* Official Faculty Decision & Action Recording Form */}
      <div className="glass-card" style={{ padding: '28px', borderTop: '2px solid #6366F1' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Lock size={18} color="#8B5CF6" /> Record Official Faculty Review Decision
        </h3>

        {successMsg && (
          <div style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', color: '#34D399', fontSize: '0.85rem', marginBottom: '16px' }}>
            {successMsg}
          </div>
        )}

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Official Review Status *
            </label>
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value as ReviewStatus)}
              style={{
                width: '100%',
                padding: '12px 14px',
                backgroundColor: '#1E293B',
                border: '1px solid rgba(255,255,255,0.15)',
                borderRadius: '8px',
                color: '#F8FAFC',
                fontSize: '0.88rem',
                fontWeight: 600,
                outline: 'none',
              }}
            >
              <option value="UNREVIEWED" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                UNREVIEWED — Pending Proctor Review
              </option>
              <option value="UNDER_REVIEW" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                UNDER_REVIEW — Active Audit in Progress
              </option>
              <option value="REVIEWED" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                REVIEWED — Exam Telemetry Audited
              </option>
              <option value="CLEARED" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                CLEARED — Cleared of Integrity Suspicion
              </option>
              <option value="FLAGGED_FOR_FURTHER_REVIEW" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                FLAGGED_FOR_FURTHER_REVIEW — Escalate to Academic Committee
              </option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Faculty Audit Notes & Resolution Findings
            </label>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Record rationale, artifact inspection findings, or committee escalation details..."
              style={{
                width: '100%',
                padding: '12px 14px',
                backgroundColor: '#1E293B',
                border: '1px solid rgba(255,255,255,0.12)',
                borderRadius: '8px',
                color: '#F8FAFC',
                fontSize: '0.85rem',
                outline: 'none',
                boxSizing: 'border-box',
              }}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '8px' }}>
            <button
              className="btn-primary"
              onClick={handleSaveFacultyReview}
              disabled={updating}
              style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 20px' }}
            >
              <Send size={16} /> {updating ? 'Saving Audit Record...' : 'Save Official Decision Record'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

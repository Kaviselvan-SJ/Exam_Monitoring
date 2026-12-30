import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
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
import { LLMReviewResult, ReviewHistory, StudentExamSession, ReviewStatus, ExamSession } from '../types';
import {
  requestStudentLLMReview,
  fetchStudentSessionDetails,
  fetchStudentLLMReview,
  fetchReviewHistory,
  fetchSessionStudents,
  updateStudentReviewStatus,
  fetchExamSessionById,
} from '../api/client';

export const LLMReviewPage: React.FC = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const navigate = useNavigate();

  const [session, setSession] = useState<ExamSession | null>(null);
  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [sessionStudents, setSessionStudents] = useState<StudentExamSession[]>([]);
  const [history, setHistory] = useState<ReviewHistory | null>(null);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [review, setReview] = useState<LLMReviewResult | null>(null);
  const [customQuestion, setCustomQuestion] = useState<string>('');
  const [referenceCode, setReferenceCode] = useState('');
  const [isEditingQuestion, setIsEditingQuestion] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [initializing, setInitializing] = useState(true);
  const [updating, setUpdating] = useState<boolean>(false);

  const [selectedStatus, setSelectedStatus] = useState<ReviewStatus>('UNREVIEWED');
  const [notes, setNotes] = useState<string>('');
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadData = async () => {
    if (!sessionId || !studentId) return;
    const [sessDetails, sDetails, existingReview, stuList, reviewHistory] = await Promise.all([
      fetchExamSessionById(sessionId),
      fetchStudentSessionDetails(sessionId, studentId),
      fetchStudentLLMReview(sessionId, studentId),
      fetchSessionStudents(sessionId),
      fetchReviewHistory(sessionId, studentId),
    ]);
    setSession(sessDetails);
    setHistory(reviewHistory);
    setReview(existingReview);
    setStudent(sDetails);
    setSessionStudents(stuList || []);
    setCustomQuestion(existingReview?.exam_question ?? sessDetails?.exam_question ?? "");

    if (sDetails?.review_status) {
      setSelectedStatus(sDetails.review_status);
    }
    setNotes(sDetails?.review_notes ?? "");
  };

  useEffect(() => {
    setReferenceCode('');
    void loadData().finally(() => setInitializing(false));
  }, [sessionId, studentId]);

  const handleGenerateReview = async () => {
    if (!sessionId || !studentId) return;
    setLoading(true);
    setSuccessMsg(null);
    setReviewError(null);
    const qToSend = customQuestion.trim() || undefined;
    const res = await requestStudentLLMReview(sessionId, studentId, qToSend, referenceCode.trim() || undefined);
    if (res) {
      setReview(res);
      setReferenceCode('');
      setHistory(await fetchReviewHistory(sessionId, studentId));
      setReviewError(null);
    } else {
      setReviewError("The assessment could not be confirmed. Refresh the review history before trying again.");
    }
    setLoading(false);
  };

  const handleSaveFacultyReview = async () => {
    if (!sessionId || !studentId) return;
    setUpdating(true);
    setSuccessMsg(null);
    setReviewError(null);
    const ok = await updateStudentReviewStatus(sessionId, studentId, selectedStatus, notes, review?.review_id);
    if (ok) {
      setSuccessMsg('Faculty audit record updated successfully.');
      await loadData();
    } else {
      setReviewError('The decision could not be saved. Try again.');
    }
    setUpdating(false);
  };

  const assignedQuestion = customQuestion || review?.exam_question || session?.exam_question;
  const comparisons: Array<{ ids: string[], finding: string, source: string }> =
    review?.evidence_summary?.code_comparisons ?? [];

  if (initializing) return <p role="status">Loading the student assessment…</p>;
  if (!session || !student) return (
    <section className="workspace-stack">
      <h1>Student assessment unavailable</h1>
      <p className="inline-error" role="alert">The examination or candidate could not be loaded.</p>
      <Link to={session ? `/sessions/${sessionId}` : '/sessions'}>Back to {session ? 'exam roster' : 'examinations'}</Link>
    </section>
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', minWidth: 0, maxWidth: '1100px', margin: '0 auto', paddingBottom: '40px', overflowWrap: 'anywhere' }}>
      {reviewError && <p role="alert" className="inline-error">{reviewError}</p>}
      {/* Header Navigation */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
        <div className="workspace-heading-group">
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
            {sessionStudents.length > 0 && (
              <div className="workspace-controls" style={{ marginTop: '6px' }}>
                <label htmlFor="assessment-candidate">Switch candidate</label>
                <select
                  id="assessment-candidate"
                  value={studentId}
                  onChange={(e) => navigate(`/sessions/${sessionId}/students/${e.target.value}/llm-review`)}
                  style={{
                    padding: '4px 10px',
                    backgroundColor: '#1E293B',
                    color: '#F8FAFC',
                    colorScheme: 'dark',
                    borderRadius: '6px',
                    border: '1px solid rgba(255,255,255,0.18)',
                    fontSize: '0.8rem',
                    fontWeight: 600,
                    maxWidth: '100%',
                    cursor: 'pointer',
                  }}
                >
                  {sessionStudents.map((s) => (
                    <option key={s.student_id} value={s.student_id} style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>
                      {s.name} ({s.roll_number}) — {s.review_status}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
        </div>

        <button
          className="btn-primary"
          onClick={handleGenerateReview}
          disabled={loading || updating}
          style={{ background: '#395bad', display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 20px' }}
        >
          <Sparkles size={16} /> {loading ? 'Analyzing Telemetry Evidence...' : 'Generate assessment'}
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
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px', flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <BookOpen size={18} color="#38BDF8" />
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#38BDF8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Assigned Exam / Lab Question Context
            </h3>
          </div>
          <button
            onClick={() => setIsEditingQuestion(!isEditingQuestion)}
            style={{
              background: isEditingQuestion ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.2)',
              borderRadius: '6px',
              color: isEditingQuestion ? '#60A5FA' : '#94A3B8',
              fontSize: '0.78rem',
              fontWeight: 600,
              padding: '4px 10px',
              cursor: 'pointer',
            }}
          >
            {isEditingQuestion ? 'Done Editing' : 'Edit / Refine Question'}
          </button>
        </div>

        {isEditingQuestion ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <textarea
              aria-label="Assessment question"
              maxLength={10000}
              value={customQuestion}
              onChange={(e) => setCustomQuestion(e.target.value)}
              placeholder="Enter or refine the examination question to evaluate candidate telemetry against..."
              rows={4}
              style={{
                width: '100%',
                padding: '12px 14px',
                backgroundColor: '#0F172A',
                color: '#F8FAFC',
                colorScheme: 'dark',
                borderRadius: '8px',
                border: '1px solid rgba(59, 130, 246, 0.5)',
                fontSize: '0.9rem',
                lineHeight: 1.5,
                outline: 'none',
              }}
            />
            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              The next assessment checks recorded code against this question. It cannot run the code or verify a submission.
            </p>
          </div>
        ) : assignedQuestion ? (
          <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: '14px 18px', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)', color: '#F1F5F9', fontSize: '0.92rem', lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
            {assignedQuestion}
          </div>
        ) : (
          <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', fontStyle: 'italic' }}>
            Standard examination session (no specific custom lab question configured). Click 'Edit / Refine Question' to add one.
          </div>
        )}
      </div>

      {session?.capture_clipboard_text ? (
        <details className="glass-card" style={{ padding: 16 }}>
          <summary style={{ cursor: 'pointer', fontWeight: 650 }}>Compare with reference code (optional)</summary>
          <p style={{ marginBlock: 10 }}>Complete code excerpts are automatically checked against other students in this exam.
            Add a solution here to check for an exact clipboard match when you generate the next assessment.
            The exam server ignores line endings and outer whitespace. It discards the reference after comparison.</p>
          <textarea rows={5} aria-label="Reference code" maxLength={2000} spellCheck={false}
            placeholder="Paste reference code here (up to 2,000 characters)" value={referenceCode}
            onChange={event => setReferenceCode(event.target.value)}
            style={{ width: '100%', fontFamily: 'monospace', padding: 12, background: '#101827', color: '#eef4ff' }} />
        </details>
      ) : (
        <p>Clipboard text capture was off for this exam. Only metadata and timing can be reviewed.</p>
      )}

      {/* Main Review Presentation */}
      {loading ? (
        <div className="glass-card" style={{ padding: '60px', textAlign: 'center', color: 'var(--text-muted)' }}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
            <Activity size={32} color="#8B5CF6" className="animate-spin" />
            <div style={{ fontSize: '1rem', color: '#F8FAFC', fontWeight: 600 }}>Analyzing student telemetry timeline...</div>
            <div style={{ fontSize: '0.85rem' }}>External review can take a minute. Keep this page open while the assessment is saved.</div>
          </div>
        </div>
      ) : review ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {review.evidence_summary?.review_summary && (
            <section className="glass-card" style={{ padding: 20, lineHeight: 1.65 }}>
              <strong style={{ color: '#a5b4fc' }}>{review.evidence_summary.review_summary.priority}</strong>
              <h2>{review.evidence_summary.review_summary.headline}</h2>
              <p>{review.evidence_summary.review_summary.reason}</p>
              <p>{review.evidence_summary.review_summary.action}</p>
            </section>
          )}
          {comparisons.length > 0 && (
            <section className="glass-card" style={{ padding: 20, lineHeight: 1.6 }}>
              <h2>Copied code and possible sources</h2>
              <p>Showing {comparisons.length} of {review.evidence_summary?.code_comparison_count} comparisons.
                Check the exam rules and submitted work before deciding whether a source was permitted.</p>
              {comparisons.map(item => (
                <article key={item.ids[0]} style={{ borderTop: '1px solid #374151', marginTop: 12, paddingTop: 12 }}>
                  <strong>{item.finding}</strong>
                  <p>{item.source}</p>
                  {item.ids.map((id, index) => (
                    <Link key={id} style={{ color: '#b8caff', marginRight: 16 }}
                      to={`/sessions/${sessionId}/students/${studentId}/timeline?event=${encodeURIComponent(id)}`}>
                      {index === 0 ? 'View clipboard event' : `Related event ${index}`}
                    </Link>
                  ))}
                </article>
              ))}
            </section>
          )}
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
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Restricted App Incidents</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.blocked_application_violations || 0) > 0 ? '#EF4444' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.blocked_application_violations ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Restricted Site Attempts</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.blocked_website_violations || 0) > 0 ? '#EF4444' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.blocked_website_violations ?? 0}
                </div>
              </div>
              <div className="glass-card" style={{ padding: '16px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>Rule Findings</span>
                <div style={{ fontSize: '1.4rem', fontWeight: 800, color: (review.evidence_summary.rules_triggered_count || 0) > 0 ? '#F59E0B' : '#10B981', marginTop: '4px' }}>
                  {review.evidence_summary.rules_triggered_count ?? 0}
                </div>
              </div>

            </div>
          )}

          {review.evidence_summary?.copy_count != null && (
            <section className="glass-card" style={{ padding: 18, lineHeight: 1.7 }}>
              <h2>Clipboard and browser evidence</h2>
              <p>{review.evidence_summary.copy_count} clipboard changes · {review.evidence_summary.excerpt_count} text excerpts · {review.evidence_summary.code_copy_count} code-like excerpts</p>
              <p>{review.evidence_summary.search_count} searches · {review.evidence_summary.ai_site_visit_count} AI site visits · {review.evidence_summary.web_then_copy_count} followed by clipboard activity</p>
              <p>{review.evidence_summary.copy_then_edit_count} substantial clipboard changes followed by a file change within 30 seconds</p>
              {review.evidence_summary.excerpt_count > 0 && (
                <p><strong>{review.evidence_summary.shared_code_count} exact code matches with another student</strong></p>
              )}
              {review.evidence_summary.reference_supplied && (
                <p><strong>{review.evidence_summary.reference_match_count} exact matches with the faculty reference</strong></p>
              )}
              <p>Matches compare complete excerpts only. Check the submitted work and permitted starter code.</p>
            </section>
          )}
          <section aria-label="Assessment provenance">
            <h2>Assessment provenance</h2>
            <p>Question used: {review.exam_question ?? "No question supplied"}</p>
            {review.provenance ? (
              <>
                <p>{review.provenance.provider} / {review.provenance.model}</p>
                {review.provenance.fallback_reason && (
                  <p role="status" style={{ color: '#FBBF24' }}>
                    Local rules generated this assessment. {review.provenance.fallback_reason}
                  </p>
                )}
                <p>Requested by {review.provenance.requester_id} / {new Date(review.provenance.snapshot_at).toLocaleString()}</p>
                <p>Selected {review.provenance.selected_events} of {review.provenance.total_events} recorded events.</p>
              </>
            ) : <p>This earlier revision has no recorded provenance.</p>}
          </section>

          {/* Assessment Output Card */}
          <div className="glass-card" style={{ padding: '24px', borderLeft: '4px solid #8B5CF6', display: 'flex', flexDirection: 'column', gap: '18px' }}>
            <div>
              <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#A78BFA', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                Assisted assessment
              </span>
              <p style={{ fontSize: '0.96rem', color: '#FFF', marginTop: '8px', lineHeight: 1.6 }}>{review.assessment}</p>
            </div>

            {/* Observations & Potential Concerns */}
            <div className="workspace-columns">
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
            <div className="workspace-columns">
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
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '8px', padding: '8px 12px', background: 'rgba(255,255,255,0.02)', borderRadius: '6px', fontSize: '0.82rem' }}>
                    <span style={{ color: 'var(--text-muted)', fontFamily: 'monospace' }}>{ev.timestamp ? (Number.isNaN(Date.parse(ev.timestamp)) ? ev.timestamp : new Date(ev.timestamp).toLocaleString()) : '--:--:--'}</span>
                    {ev.event_id ? (
                      <Link to={`/sessions/${sessionId}/students/${studentId}/timeline?event=${encodeURIComponent(ev.event_id)}`}>{ev.event}</Link>
                    ) : <strong>{ev.event}</strong>}
                    {(ev.significance || ev.detail) && <span style={{ color: 'var(--text-secondary)' }}>— {ev.significance || ev.detail}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

        </div>
      ) : (
        <div className="glass-card" style={{ padding: '40px', textAlign: 'center', color: 'var(--text-muted)' }}>
          Click <strong style={{ color: '#FFF' }}>"Generate assessment"</strong> above to request an evidence-backed secondary review for candidate {student?.name || studentId}.
        </div>
      )}

      {/* Official Faculty Decision & Action Recording Form */}
      <div className="glass-card" style={{ padding: '28px', borderTop: '2px solid #6366F1' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--text-primary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Lock size={18} color="#8B5CF6" /> Record Official Faculty Review Decision
        </h3>

        {successMsg && (
          <div role="status" style={{ padding: '12px 16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', borderRadius: '8px', color: '#34D399', fontSize: '0.85rem', marginBottom: '16px' }}>
            {successMsg}
          </div>
        )}

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div>
            <label htmlFor="decision-status" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Official Review Status *
            </label>
            <select
              id="decision-status"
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
                colorScheme: 'dark',
                cursor: 'pointer',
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
            <label htmlFor="decision-notes" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Faculty Audit Notes & Resolution Findings
            </label>
            <textarea
              id="decision-notes"
              maxLength={10000}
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
                boxSizing: 'border-box',
              }}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '8px' }}>
            <button
              className="btn-primary"
              onClick={handleSaveFacultyReview}
              disabled={updating || loading}
              style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '10px 20px' }}
            >
              <Send size={16} /> {updating ? 'Saving Audit Record...' : 'Save Official Decision Record'}
            </button>
          </div>
        </div>
      </div>
      <section aria-label="Review history">
        <h2>Review history</h2>
        {history === null ? <p>Review history is unavailable.</p> : (
          <>
            <h3>Assisted assessments</h3>
            {history.reviews.length ? <ul style={{ paddingLeft: 20 }}>
              {history.reviews.map(item => <li key={item.review_id}>
                <button className="btn-secondary" disabled={loading || updating || item.review_id === review?.review_id}
                  onClick={async () => {
                    if (!sessionId || !studentId) return;
                    const selected = await fetchStudentLLMReview(sessionId, studentId, item.review_id);
                    if (selected) {
                      setReview(selected);
                      setReferenceCode('');
                      setCustomQuestion(selected.exam_question ?? session?.exam_question ?? '');
                      setReviewError(null);
                    }
                    else setReviewError('This assessment revision could not be loaded.');
                  }}>
                  {new Date(item.created_at).toLocaleString()} / {item.provenance?.provider ?? 'legacy'}
                </button>
              </li>)}
            </ul> : <p>No assisted assessments recorded.</p>}
            <h3>Staff decisions</h3>
            {history.staff_decisions.length ? <ul style={{ paddingLeft: 20 }}>
              {history.staff_decisions.map(item => <li key={item.decision_id}>
                <p>{new Date(item.created_at).toLocaleString()} / {item.review_status} / {item.author_id}</p>
                {item.notes && <p>{item.notes}</p>}
                {item.assessment_id && <small>Assessment {item.assessment_id}</small>}
              </li>)}
            </ul> : <p>No staff decisions recorded.</p>}
          </>
        )}
      </section>
    </div>
  );
};

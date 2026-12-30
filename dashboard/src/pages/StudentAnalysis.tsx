import './StudentAnalysis.css';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { fetchStudentAnalysis, fetchStudentSessionDetails } from '../api/client';
import { StudentAnalysisResult, StudentExamSession } from '../types';

export const StudentAnalysis = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const [analysis, setAnalysis] = useState<StudentAnalysisResult | null>(null);
  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  const path = `/sessions/${sessionId}/students/${studentId}`;

  useEffect(() => {
    if (!sessionId || !studentId) return;
    let current = true;
    setLoading(true);
    Promise.all([fetchStudentAnalysis(sessionId, studentId), fetchStudentSessionDetails(sessionId, studentId)])
      .then(([result, participation]) => {
        if (!current) return;
        setAnalysis(result);
        setStudent(participation);
        setLoading(false);
      });
    return () => { current = false; };
  }, [sessionId, studentId, revision]);

  const summary = analysis?.review_summary;
  const parts = analysis?.score_components;
  const points = (fraction: number) => (fraction * 100).toFixed(1);
  const ordered = [...(analysis?.indicators ?? [])].sort((a, b) =>
    ['HIGH', 'MEDIUM', 'LOW'].indexOf(a.severity) - ['HIGH', 'MEDIUM', 'LOW'].indexOf(b.severity));

  return (
    <section className="evidence-analysis">
      <header>
        <Link to={`/sessions/${sessionId}`}>Back to exam roster</Link>
        <h1>Student evidence analysis</h1>
        <p>{student?.name || studentId}{student?.roll_number && ` / ${student.roll_number}`}</p>
      </header>
      <nav aria-label="Student evidence">
        <Link className="btn-secondary" to={`${path}/timeline`}>Observed activity</Link>
        <Link className="btn-primary" to={`${path}/llm-review`}>Assessment and staff decisions</Link>
        <button className="btn-secondary" disabled={loading} onClick={() => setRevision(v => v + 1)}>Refresh</button>
      </nav>
      {loading ? <p role="status">Analyzing captured events...</p> : !analysis ? (
        <p role="alert">Analysis could not be loaded. Refresh to try again.</p>
      ) : (
        <>
          {summary && (
            <section className="glass-card evidence-summary" data-level={summary.score >= 0.65 ? 'high' : 'routine'}>
              <div>
                <strong className="evidence-label">{summary.priority}</strong>
                <h2>{summary.headline}</h2>
                <p>{summary.reason}</p>
                <p><strong>Next step</strong> &nbsp;{summary.action}</p>
              </div>
              <div className="evidence-score">
                <span>{summary.rules_only ? 'Rule priority' : 'Review priority'}</span>
                <div><strong>{Math.round(summary.score * 100)}</strong> / 100</div>
                <small>Only faculty can determine misconduct.</small>
              </div>
            </section>
          )}
          <section className="glass-card evidence-coverage">
            <h2>Evidence coverage</h2>
            <p>{analysis.coverage.analyzed} of {analysis.coverage.received} records analyzed
              {' · '}{analysis.monitoring_status.replace(/_/g, ' ').toLowerCase()}</p>
            {!!analysis.coverage.lifecycle && <p>Excluded {analysis.coverage.lifecycle} submission or exam-end
              {analysis.coverage.lifecycle === 1 ? ' record' : ' records'} from behavioral scoring.</p>}
            {!!analysis.coverage.excluded && <p>{analysis.coverage.excluded} duplicate or invalid records excluded.</p>}
            {analysis.analysis_status !== 'READY' && <p role="status">{analysis.explanation}</p>}
          </section>
          {analysis.analysis_status === 'READY' && <>
            <section>
              <h2>Evidence behind the recommendation</h2>
              {ordered.length ? (
                <ul className="evidence-findings">
                  {ordered.map(finding => (
                    <li className="glass-card" key={finding.type}>
                      <div>
                        <strong>{finding.type.replace(/_/g, ' ').toLowerCase()}</strong>
                        <span data-severity={finding.severity}>{finding.severity}</span>
                      </div>
                      <p>{finding.description}</p>
                      {Array.from({ length: Math.ceil(finding.evidence_event_ids.length / 40) }, (_, i) => {
                        const ids = finding.evidence_event_ids.slice(i * 40, (i + 1) * 40);
                        return <Link key={i} to={{ pathname: `${path}/timeline`, search: new URLSearchParams(
                          ids.map(id => ['event', id]),
                        ).toString() }}>
                          {finding.evidence_event_ids.length > 40
                            ? `View events ${i * 40 + 1}–${i * 40 + ids.length}`
                            : `View ${ids.length} supporting ${ids.length === 1 ? 'event' : 'events'}`}
                        </Link>;
                      })}
                    </li>
                  ))}
                </ul>
              ) : <p>No behavioral rule triggered in the analyzed events.</p>}
            </section>
            {analysis.ml_status === 'AVAILABLE' ? (
              <section className="glass-card evidence-method">
                <h2>How the score was determined</h2>
                {parts && (
                  <p>The activity rules set a minimum of <strong>{Math.round(parts.rule_floor * 100)} points</strong>.
                    The weighted calculation produced <strong>{points(parts.weighted)} points</strong>.
                    The higher value sets the review priority. The roster uses live rules only.</p>
                )}
                {analysis.ml_is_anomaly != null && (
                  <p><strong>{analysis.ml_is_anomaly ? 'Unusual activity pattern. ' : 'Within the model’s usual range. '}</strong>
                    The anomaly score of {analysis.ml_anomaly_score?.toFixed(4)} is
                    {analysis.ml_is_anomaly ? ' above ' : ' at or below '}the fitted cutoff of {analysis.ml_anomaly_threshold?.toFixed(4)}.
                    The comparison uses synthetic training sessions. Unusual behavior can have ordinary explanations.</p>
                )}
                <details>
                  <summary>Model details and calculation</summary>
                  {parts && <p>Classifier {points(parts.classifier)} + anomaly {points(parts.anomaly)} + rule indicators
                    {' '}{points(parts.indicators)} = {points(parts.weighted)} weighted points, rounded for display.
                    Only the part above the anomaly cutoff contributes.</p>}
                  <p>The classifier’s closest pattern was <strong>{analysis.ml_predicted_label}</strong>.
                    It sees window changes, searches, site counts, AI visits, clipboard frequency and search-to-copy timing.
                    It cannot assess restricted processes or code contents. Its label cannot clear a policy finding.</p>
                  {analysis.features?.app_switch_count != null && <p>
                    Window or title changes {analysis.features.context_switch_count} · Changes between applications
                    {' '}{analysis.features.app_switch_count} · Peak in one minute {analysis.features.peak_app_switch_count}
                  </p>}
                  <h3>Class weights</h3>
                  <p>These uncalibrated weights describe similarity to training examples. They do not estimate the probability of cheating.</p>
                  <ul>
                    {Object.entries(analysis.ml_probabilities ?? {}).sort((a, b) => b[1] - a[1]).map(([label, value]) => (
                      <li key={label}>{label.replace(/_/g, ' ')} · {points(value)}%</li>
                    ))}
                  </ul>
                  <small title={analysis.model_version ?? undefined}>Model {analysis.model_version?.slice(0, 12)}</small>
                </details>
              </section>
            ) : <p>Model unavailable. Only recorded rule evidence is shown.</p>}
          </>}
        </>
      )}
    </section>
  );
};

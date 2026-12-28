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

  return (
    <section style={{ display: 'grid', gap: 20 }}>
      <header>
        <Link to={`/sessions/${sessionId}`}>Back to exam roster</Link>
        <h1>Student evidence analysis</h1>
        <p>{student?.name || studentId}{student?.roll_number && ` · ${student.roll_number}`}</p>
      </header>
      <nav aria-label="Student evidence" style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
        <Link className="btn-secondary" to={`${path}/timeline`}>Observed activity</Link>
        <Link className="btn-secondary" to={`${path}/llm-review`}>Assessment and staff decisions</Link>
        <button className="btn-secondary" disabled={loading} onClick={() => setRevision(v => v + 1)}>Refresh</button>
      </nav>
      {loading ? <p role="status">Analyzing captured events...</p> : !analysis ? (
        <p role="alert">Analysis could not be loaded. Refresh to try again.</p>
      ) : (
        <>
          <section>
            <h2>Evidence coverage</h2>
            <p>{analysis.coverage.analyzed} behavioral events analyzed of {analysis.coverage.received} received.</p>
            <p>Monitoring state: {analysis.monitoring_status.replace(/_/g, ' ').toLowerCase()}</p>
            {analysis.analysis_status !== 'READY' && <p role="status">{analysis.explanation}</p>}
          </section>
          {analysis.analysis_status === 'READY' && <>
            <section>
              <h2>Rule findings</h2>
              {analysis.indicators.length ? (
                <ul style={{ display: 'grid', gap: 14, paddingLeft: 20 }}>
                  {analysis.indicators.map(finding => (
                    <li key={finding.type}>
                      <strong>{finding.type.replace(/_/g, ' ')} / {finding.severity}</strong>
                      <p>{finding.description}</p>
                      <Link to={{ pathname: `${path}/timeline`, search: new URLSearchParams(
                        finding.evidence_event_ids.slice(0, 40).map(id => ['event', id]),
                      ).toString() }}>View {Math.min(finding.evidence_event_ids.length, 40)} supporting events</Link>
                    </li>
                  ))}
                </ul>
              ) : <p>No rules triggered in the analyzed events.</p>}
            </section>
            <section>
              <h2>Model prediction</h2>
              <p>The composite score includes behavioral rules, code comparisons and the model prediction.
                The roster shows live activity rules only. Neither score is a probability of cheating.</p>
              {analysis.ml_status === 'AVAILABLE' ? <>
                <p>Predicted pattern: <strong>{analysis.ml_predicted_label}</strong></p>
                <p>Composite risk score {analysis.risk_score == null ? 'unavailable' : Math.round(analysis.risk_score * 100) + '%'} / {analysis.risk_level}</p>
                <p>Anomaly score: {analysis.ml_anomaly_score?.toFixed(3)}</p>
                <h3>Uncalibrated class probabilities</h3>
                <ul style={{ paddingLeft: 20 }}>
                  {Object.entries(analysis.ml_probabilities ?? {}).map(([label, value]) => (
                    <li key={label}>{label}: {(value * 100).toFixed(1)}%</li>
                  ))}
                </ul>
                <p title={analysis.model_version ?? undefined}>Model artifact {analysis.model_version?.slice(0, 12)}</p>
              </> : <p>Model prediction unavailable. The rule findings can still be reviewed.</p>}
            </section>
          </>}
        </>
      )}
    </section>
  );
};

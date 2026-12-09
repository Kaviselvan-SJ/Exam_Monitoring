import { FormEvent, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { deleteExamSession, fetchLabs, requestError, searchExamSessions } from '../api/client';
import { ExamSession, LabDirectory } from '../types';

const PAGE_SIZE = 50;

export function SessionList({ overview = false }: { overview?: boolean }) {
  const [params, setParams] = useSearchParams();
  const [directory, setDirectory] = useState<LabDirectory | null>(null);
  const [rows, setRows] = useState<ExamSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [directoryError, setDirectoryError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [deleting, setDeleting] = useState<ExamSession | null>(null);
  const [saving, setSaving] = useState(false);
  const lab = params.get('lab') ?? '';
  const status = params.get('status') ?? (overview ? 'ACTIVE' : 'ALL');
  const search = params.get('q') ?? '';
  const [draft, setDraft] = useState(search);
  const offset = Number(params.get('offset')) || 0;

  useEffect(() => {
    fetchLabs().then(data => { setDirectory(data); setDirectoryError(''); })
      .catch(err => setDirectoryError(requestError(err, 'Laboratories could not be loaded.')));
  }, [refresh]);
  useEffect(() => setDraft(search), [search]);
  useEffect(() => {
    const controller = new AbortController();
    let requesting = false;
    const load = async () => {
      if (requesting) return;
      requesting = true;
      try {
        const exams = await searchExamSessions({
          lab_id: lab || undefined, status: status === "ALL" ? undefined : status, search: search || undefined,
          limit: PAGE_SIZE, offset: Math.max(0, offset),
        }, controller.signal);
        if (!controller.signal.aborted) { setRows(exams); setError(''); }
      } catch (err) {
        if (!controller.signal.aborted) setError(requestError(err, 'Exams could not be refreshed.'));
      } finally {
        requesting = false;
        if (!controller.signal.aborted) setLoading(false);
      }
    };
    setRows([]);
    setLoading(true);
    void load();
    const interval = window.setInterval(load, 10000);
    return () => { controller.abort(); window.clearInterval(interval); };
  }, [lab, status, search, offset, refresh]);

  const change = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (key !== 'offset') next.delete('offset');
    if (value !== '') next.set(key, value); else next.delete(key);
    setParams(next);
  };
  const deleteRecord = async () => {
    if (!deleting) return;
    setSaving(true);
    const ok = await deleteExamSession(deleting.session_id);
    setSaving(false);
    if (!ok) { setError('The exam could not be deleted. Verify access and try again.'); return; }
    setDeleting(null);
    setRefresh(value => value + 1);
  };

  return <section className="workspace-stack">
    <header className="workspace-header">
      <div><h1>{overview ? 'Monitoring overview' : 'Examinations'}</h1><p>{directory?.institution_name}</p></div>
      <Link className="btn-primary" to={`/sessions/create${lab ? '?lab=' + encodeURIComponent(lab) : ''}`}>Create exam</Link>
    </header>
    <form className="workspace-controls" onSubmit={(event: FormEvent) => { event.preventDefault(); change('q', draft.trim()); }}>
      <label>Laboratory<select value={lab} onChange={event => change('lab', event.target.value)}>
        <option value="">All assigned labs</option>
        {directory?.labs.map(item => <option key={item.lab_id} value={item.lab_id}>{item.name}</option>)}
      </select></label>
      <label>Status<select value={status} onChange={event => change('status', event.target.value)}>
        <option value="ALL">All statuses</option>
        {['ACTIVE', 'UPCOMING', 'ENDED', 'CANCELLED'].map(value => <option key={value} value={value}>{value}</option>)}
      </select></label>
      <label>Exam name or code<input value={draft} maxLength={100} onChange={event => setDraft(event.target.value)} /></label>
      <button className="btn-secondary">Search</button>
      <button className="btn-secondary" type="button" onClick={() => setRefresh(value => value + 1)}>Refresh</button>
    </form>
    {directoryError && <p role="alert" className="inline-error">{directoryError}</p>}
    {error && <p role="alert" className="inline-error">{error}</p>}
    {loading && <p role="status">Loading examinations...</p>}
    {!loading && !error && rows.length === 0 && <p>No exams match the current filters.</p>}
    {rows.length > 0 && <div className="table-wrap"><table className="workspace-table">
      <thead><tr><th>Examination</th><th>Lab</th><th>Schedule (IST)</th><th>Status</th><th>Online / roster</th><th>Review</th><th>Actions</th></tr></thead>
      <tbody>{rows.map(exam => <tr key={exam.session_id}>
        <th scope="row"><Link to={`/sessions/${exam.session_id}${lab ? '?lab=' + encodeURIComponent(lab) : ''}`}>{exam.session_name}</Link><small>{exam.session_code}</small></th>
        <td>{exam.lab_name ?? 'Unassigned'}</td>
        <td>{exam.start_time_ist.replace(/ IST$/, '')}<small>{exam.end_time_ist.replace(/ IST$/, '')}</small></td>
        <td><span className={`exam-state state-${exam.status.toLowerCase()}`}>{exam.status}</span></td>
        <td>{exam.active_students} / {exam.total_students}</td>
        <td>{exam.requires_review} for review<small>{exam.high_risk_signals} high-risk signals</small></td>
        <td>{exam.status === 'ENDED' && <button className="btn-secondary" onClick={() => setDeleting(exam)}>Delete</button>}</td>
      </tr>)}</tbody>
    </table></div>}
    <div className="workspace-controls">
      <button className="btn-secondary" disabled={offset <= 0 || loading} onClick={() => change('offset', String(Math.max(0, offset - PAGE_SIZE)))}>Previous</button>
      <button className="btn-secondary" disabled={rows.length < PAGE_SIZE || loading} onClick={() => change('offset', String(offset + PAGE_SIZE))}>Next</button>
      {rows.length > 0 && <span>Showing {offset + 1} to {offset + rows.length}</span>}
    </div>
    {deleting && <section className="workspace-confirmation" role="alert" aria-label="Confirm exam deletion">
      <h2>Delete {deleting.session_name}?</h2>
      <p>Export any student records you need first. Deletion permanently removes the exam evidence.</p>
      <div className="workspace-controls">
        <button type="button" className="btn-secondary" disabled={saving} onClick={() => setDeleting(null)}>Cancel</button>
        <button type="button" className="btn-primary danger" disabled={saving} onClick={deleteRecord}>{saving ? 'Deleting...' : 'Delete exam'}</button>
      </div>
    </section>}
  </section>;
}

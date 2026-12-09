import { FormEvent, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { exportSessionReport, fetchLabs, requestError, searchExamSessions } from '../api/client';
import { ExamSession, LabDirectory } from '../types';

export function Reports() {
  const [directory, setDirectory] = useState<LabDirectory | null>(null);
  const [lab, setLab] = useState('');
  const [search, setSearch] = useState('');
  const [exams, setExams] = useState<ExamSession[]>([]);
  const [selected, setSelected] = useState('');
  const [error, setError] = useState('');
  const [directoryError, setDirectoryError] = useState('');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);

  const load = async (labId: string, text: string) => {
    setLoading(true); setError(''); setNote('');
    try {
      const result = await searchExamSessions({ lab_id: labId || undefined, search: text || undefined, limit: 100 });
      setExams(result); setSelected(result[0]?.session_id ?? '');
      if (result.length === 100) setNote('Narrow the search to find other exams.');
    } catch (err) {
      setExams([]); setSelected(''); setError(requestError(err, 'Exam reports could not be loaded.'));
    } finally { setLoading(false); }
  };
  useEffect(() => {
    fetchLabs().then(setDirectory).catch(err => setDirectoryError(requestError(err, 'Labs could not be loaded.')));
    void load('', '');
  }, []);
  const download = async (format: 'json' | 'csv') => {
    setLoading(true); setError(''); setNote('');
    try {
      await exportSessionReport(selected, format);
      setNote('Report download started.');
    } catch (err) { setError(requestError(err, 'Report download failed. Try again.')); }
    finally { setLoading(false); }
  };

  return <section className="workspace-stack">
    <header className="workspace-header"><div><h1>Exam reports</h1><p>{directory?.institution_name}</p></div></header>
    <form className="workspace-controls" onSubmit={(event: FormEvent) => { event.preventDefault(); void load(lab, search.trim()); }}>
      <label>Laboratory<select value={lab} disabled={loading} onChange={event => {
        setLab(event.target.value); void load(event.target.value, search.trim());
      }}>
        <option value="">All assigned labs</option>
        {directory?.labs.map(item => <option key={item.lab_id} value={item.lab_id}>{item.name}</option>)}
      </select></label>
      <label>Exam name or code<input maxLength={100} value={search} onChange={event => setSearch(event.target.value)} /></label>
      <button className="btn-secondary" disabled={loading}>Search</button>
    </form>
    {error && <p role="alert" className="inline-error">{error}</p>}
    {directoryError && <p role="alert" className="inline-error">{directoryError}</p>}
    {note && <p role="status">{note}</p>}
    {loading && <p role="status">Preparing reports...</p>}
    {!loading && !error && exams.length === 0 && <p>No exams match this search.</p>}
    {exams.length > 0 && <div className="workspace-controls">
      <label>Examination<select value={selected} disabled={loading} onChange={event => setSelected(event.target.value)}>
        {exams.map(exam => <option key={exam.session_id} value={exam.session_id}>
          {exam.session_name} ({exam.lab_name ?? 'Unassigned'})
        </option>)}
      </select></label>
      <button className="btn-primary" disabled={loading || !selected} onClick={() => void download('json')}>Download JSON</button>
      <button className="btn-secondary" disabled={loading || !selected} onClick={() => void download('csv')}>Download CSV</button>
      <Link className="btn-secondary" to={`/sessions/${selected}`}>Open roster for student records</Link>
    </div>}
  </section>;
}

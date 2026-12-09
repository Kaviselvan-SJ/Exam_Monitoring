import { FormEvent, useEffect, useState } from 'react';
import { createLab, fetchLabs, loadStaffList, requestError, setLabAssignment } from '../api/client';
import { LabDirectory, StaffUser } from '../types';

export function Labs() {
  const [directory, setDirectory] = useState<LabDirectory | null>(null);
  const [staff, setStaff] = useState<StaffUser[]>([]);
  const [name, setName] = useState('');
  const [labId, setLabId] = useState('');
  const [staffId, setStaffId] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [labs, people] = await Promise.all([fetchLabs(), loadStaffList()]);
    setDirectory(labs);
    setStaff(people);
  };
  useEffect(() => { load().catch(err => setError(requestError(err, 'Labs could not be loaded.'))); }, []);

  const save = async (task: () => Promise<unknown>, message: string) => {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await task();
      setNotice(message);
      await load().catch(err => setError(requestError(err, 'The lab directory could not be refreshed.')));
    } catch (err) {
      setError(requestError(err, 'The change could not be saved.'));
    } finally {
      setBusy(false);
    }
  };
  const addLab = (event: FormEvent) => {
    event.preventDefault();
    void save(async () => { await createLab(name.trim()); setName(''); }, 'Lab created.');
  };

  return (
    <section className="workspace-stack">
      <header className="workspace-header"><div><h1>Laboratories</h1><p>{directory?.institution_name}</p></div></header>
      {error && <p className="inline-error" role="alert">{error} <button onClick={() => load().then(() => setError('')).catch(() => undefined)}>Retry</button></p>}
      {notice && <p role="status">{notice}</p>}
      <form className="workspace-controls" onSubmit={addLab}>
        <label>Lab name<input required maxLength={255} value={name} onChange={event => setName(event.target.value)} /></label>
        <button className="btn-primary" disabled={busy || !name.trim()}>Create lab</button>
      </form>
      <form className="workspace-controls" onSubmit={event => {
        event.preventDefault();
        void save(() => setLabAssignment(labId, staffId, true), 'Staff member assigned.');
      }}>
        <label>Laboratory<select required value={labId} onChange={event => setLabId(event.target.value)}>
          <option value="">Select a lab</option>{directory?.labs.map(lab => <option key={lab.lab_id} value={lab.lab_id}>{lab.name}</option>)}
        </select></label>
        <label>Staff member<select required value={staffId} onChange={event => setStaffId(event.target.value)}>
          <option value="">Select staff</option>{staff.filter(person => person.role === 'STAFF' && person.is_active).map(person =>
            <option key={person.staff_id} value={person.staff_id}>{person.name} ({person.email})</option>)}
        </select></label>
        <button className="btn-primary" disabled={busy || !labId || !staffId}>Assign staff</button>
      </form>
      {!directory && !error && <p role="status">Loading labs...</p>}
      {directory && (directory.labs.length ? <div className="table-wrap"><table className="workspace-table">
        <thead><tr><th>Lab</th><th>Assigned staff</th></tr></thead>
        <tbody>{directory.labs.map(lab => <tr key={lab.lab_id}><th scope="row">{lab.name}</th><td>
          {lab.staff_ids.length ? <ul className="assignment-list">{lab.staff_ids.map(id => <li key={id}>
            <span>{staff.find(person => person.staff_id === id)?.name ?? id}</span>
            <button className="btn-secondary" disabled={busy} onClick={() => void save(
              () => setLabAssignment(lab.lab_id, id, false), 'Assignment removed.',
            )}>Remove</button>
          </li>)}</ul> : 'No assigned staff'}
        </td></tr>)}</tbody>
      </table></div> : <p>No laboratories have been created.</p>)}
    </section>
  );
}

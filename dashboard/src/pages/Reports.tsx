import React, { useEffect, useState } from 'react';
import { FileSpreadsheet, Download, FileText, Calendar, CheckCircle2 } from 'lucide-react';
import { ExamSession } from '../types';
import { fetchExamSessions, exportSessionReport } from '../api/client';

export const Reports: React.FC = () => {
  const [sessions, setSessions] = useState<ExamSession[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      const data = await fetchExamSessions();
      setSessions(data);
      if (data.length > 0) {
        setSelectedSessionId(data[0].session_id);
      }
      setLoading(false);
    };
    load();
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '900px', margin: '0 auto' }}>
      <div>
        <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
          Academic Integrity Audit Reports
        </h1>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          Generate institutionally compliant JSON and CSV audit reports for examination sessions.
        </p>
      </div>

      <div className="glass-card" style={{ padding: '32px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
            Select Examination Session *
          </label>
          {loading ? (
            <div style={{ padding: '10px', color: 'var(--text-muted)' }}>Loading sessions...</div>
          ) : sessions.length === 0 ? (
            <div style={{ padding: '14px', background: 'rgba(255,255,255,0.02)', borderRadius: '8px', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
              No examination sessions exist in the database yet.
            </div>
          ) : (
            <select
              value={selectedSessionId}
              onChange={(e) => setSelectedSessionId(e.target.value)}
              style={{
                width: '100%',
                padding: '12px 16px',
                backgroundColor: '#1E293B',
                border: '1px solid rgba(255,255,255,0.15)',
                borderRadius: '8px',
                color: '#F8FAFC',
                fontSize: '0.9rem',
                fontWeight: 600,
                outline: 'none',
              }}
            >
              {sessions.map((s) => (
                <option
                  key={s.session_id}
                  value={s.session_id}
                  style={{ backgroundColor: '#1E293B', color: '#F8FAFC', padding: '8px' }}
                >
                  {s.session_name} ({s.session_code}) — {s.start_date} [{s.status}]
                </option>
              ))}
            </select>
          )}
        </div>

        {selectedSessionId && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', paddingTop: '16px', borderTop: '1px solid rgba(255,255,255,0.08)' }}>
            <div style={{ padding: '24px', background: 'rgba(255,255,255,0.02)', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.06)', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <h3 style={{ fontSize: '1.05rem', fontWeight: 800, color: '#FFF', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <FileText color="#6366F1" size={20} /> JSON Audit Export
                </h3>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '6px', lineHeight: 1.5 }}>
                  Contains complete structured session metadata, full candidate event timelines, ML predictions, and faculty review logs.
                </p>
              </div>
              <button
                className="btn-primary"
                onClick={() => exportSessionReport(selectedSessionId, 'json')}
                style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}
              >
                <Download size={16} /> Download JSON Audit Bundle
              </button>
            </div>

            <div style={{ padding: '24px', background: 'rgba(255,255,255,0.02)', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.06)', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <h3 style={{ fontSize: '1.05rem', fontWeight: 800, color: '#FFF', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <FileSpreadsheet color="#34D399" size={20} /> CSV Spreadsheet Export
                </h3>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '6px', lineHeight: 1.5 }}>
                  Tabular candidate telemetry summary suitable for importing into Excel, Google Sheets, or institutional compliance tools.
                </p>
              </div>
              <button
                className="btn-secondary"
                onClick={() => exportSessionReport(selectedSessionId, 'csv')}
                style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}
              >
                <Download size={16} /> Download CSV Spreadsheet
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Calendar, Clock, Globe, PlusCircle, ArrowLeft } from 'lucide-react';
import { createExamSession, fetchLabs, requestError } from '../api/client';

import { LabDirectory } from "../types";

export const CreateSession: React.FC = () => {
  const navigate = useNavigate();

  const [query] = useSearchParams();
  const [directory, setDirectory] = useState<LabDirectory | null>(null);
  const [labId, setLabId] = useState(query.get('lab') ?? '');
  const [labError, setLabError] = useState('');
  useEffect(() => {
    fetchLabs().then(setDirectory).catch(error => setLabError(requestError(error, 'Labs could not be loaded.')));
  }, []);
  const parts = (value: Date) => Object.fromEntries(new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(value).map(part => [part.type, part.value]));
  const now = Date.now();
  const start = parts(new Date(now));
  const end = parts(new Date(now + 2 * 60 * 60 * 1000));
  const todayStr = `${start.year}-${start.month}-${start.day}`;
  const initialStartTime = `${start.hour}:${start.minute}`;
  const initialEndDate = `${end.year}-${end.month}-${end.day}`;
  const initialEndTime = `${end.hour}:${end.minute}`;

  const [sessionName, setSessionName] = useState('');
  const [sessionCode, setSessionCode] = useState('');
  const [customCode, setCustomCode] = useState(false);
  const [examType, setExamType] = useState('Programming Lab');
  const [description, setDescription] = useState('');
  const [examQuestion, setExamQuestion] = useState('');
  const [startDate, setStartDate] = useState(todayStr);
  const [startTime, setStartTime] = useState(initialStartTime);
  const [endDate, setEndDate] = useState(initialEndDate);
  const [endTime, setEndTime] = useState(initialEndTime);
  const [timezone] = useState('Asia/Kolkata');
  const [blockedApplications, setBlockedApplications] = useState<string>('');
  const [blockedWebsites, setBlockedWebsites] = useState<string>('');
  const [enforcementMode, setEnforcementMode] = useState<string>('ALERT_ONLY');
  const [notifyBlockedApp, setNotifyBlockedApp] = useState<boolean>(true);
  const [notifyBlockedWebsite, setNotifyBlockedWebsite] = useState<boolean>(true);
  const [captureClipboardText, setCaptureClipboardText] = useState(false);
  const [notifyExamEnded, setNotifyExamEnded] = useState<boolean>(true);

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const returnPath = query.get('lab') ? '/sessions?lab=' + encodeURIComponent(query.get('lab')!) : '/sessions';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    if (`${endDate}T${endTime}` <= `${startDate}T${startTime}`) {
      setErrorMessage('The end date and time must be after the start.');
      return;
    }
    setLoading(true);

    const appList = blockedApplications.split(',').map((s) => s.trim()).filter(Boolean);
    const siteList = blockedWebsites.split(',').map((s) => s.trim()).filter(Boolean);

    try {
      await createExamSession({
        lab_id: labId || undefined,
        session_name: sessionName.trim(),
        session_code: sessionCode.trim(),
        exam_type: examType.trim(),
        description,
        start_date: startDate,
        start_time: startTime,
        end_date: endDate,
        end_time: endTime,
        timezone,
        blocked_applications: appList,
        blocked_websites: siteList,
        enforcement_mode: enforcementMode,
        notify_on_blocked_app: notifyBlockedApp,
        notify_on_blocked_website: notifyBlockedWebsite,
        notify_on_exam_ended: notifyExamEnded,
        capture_clipboard_text: captureClipboardText,
        exam_question: examQuestion,
      });
      navigate(labId ? '/sessions?lab=' + encodeURIComponent(labId) : '/sessions');
    } catch (err) {
      const msg = requestError(err, 'Failed to create exam session.');
      setErrorMessage(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '800px', margin: '0 auto' }}>
      <div className="workspace-heading-group">
        <button className="btn-secondary" onClick={() => navigate(returnPath)} style={{ padding: '8px 12px' }}>
          <ArrowLeft size={16} /> Back to Sessions
        </button>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Create Examination Session
          </h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Configure and publish a new faculty-monitored examination window.
          </p>
        </div>
      </div>

      {errorMessage && (
        <div className="inline-error" role="alert">
          {errorMessage}
        </div>
      )}

      {labError && <p role="alert" className="inline-error">{labError}</p>}
      <form className="glass-card" onSubmit={handleSubmit} style={{ padding: 'clamp(16px, 4vw, 32px)', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <label className="workspace-field">Laboratory
          <select required={directory?.institution_id !== 'legacy'} value={labId} onChange={event => setLabId(event.target.value)}>
            <option value="">{directory?.institution_id === 'legacy' ? 'Legacy unassigned exam' : 'Select an assigned lab'}</option>
            {directory?.labs.map(lab => <option key={lab.lab_id} value={lab.lab_id}>{lab.name}</option>)}
          </select>
        </label>
        <div className="workspace-columns">
          <div>
            <label htmlFor="exam-name" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Session Name / Title *
            </label>
            <input
              id="exam-name"
              maxLength={255}
              type="text"
              required
              className="input-field"
              value={sessionName}
              onChange={(e) => {
                setSessionName(e.target.value);
                if (!customCode) setSessionCode(e.target.value.trim().replace(/\s+/g, '_').slice(0, 64));
              }}
              placeholder="e.g. Python_lab_sec2_batch1"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div>
            <label htmlFor="exam-code" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Session Code (Unique Student Identifier) *
            </label>
            <input
              id="exam-code"
              maxLength={64}
              type="text"
              required
              className="input-field"
              value={sessionCode}
              onChange={(e) => { setCustomCode(true); setSessionCode(e.target.value); }}
              placeholder="e.g. Python_lab_sec2_batch1"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>
        </div>

        <div className="workspace-columns">
          <div>
            <label htmlFor="exam-type" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Examination Type *
            </label>
            <input
              id="exam-type"
              maxLength={64}
              type="text"
              required
              value={examType}
              onChange={(e) => setExamType(e.target.value)}
              placeholder="e.g. Programming Lab, Final Exam, Quiz"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Timezone Reference
            </label>
            <div style={{ padding: '10px 14px', background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '8px', color: '#34D399', fontSize: '0.85rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Globe size={16} /> Indian Standard Time — IST (UTC+05:30)
            </div>
          </div>
        </div>

        <div>
          <label htmlFor="exam-description" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
            Description & Instructions
          </label>
          <textarea
            id="exam-description"
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Enter candidate instructions..."
            style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
          />
        </div>

        <div>
          <label htmlFor="exam-question" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#38BDF8', marginBottom: '8px' }}>
            Exam or lab question (optional)
          </label>
          <textarea
            id="exam-question"
            maxLength={10000}
            rows={3}
            value={examQuestion}
            onChange={(e) => setExamQuestion(e.target.value)}
            placeholder="Enter the programming problem, lab question, or theoretical statement assigned to students in this session..."
            style={{ width: '100%', padding: '10px 14px', background: 'rgba(15, 23, 42, 0.7)', border: '1px solid rgba(56, 189, 248, 0.4)', borderRadius: '8px', color: '#F1F5F9', fontSize: '0.88rem' }}
          />
        </div>

        <fieldset style={{ padding: '12px 14px', border: '1px solid var(--border-card)' }}>
          <legend>Clipboard evidence</legend>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <input type="checkbox" checked={captureClipboardText}
              onChange={event => setCaptureClipboardText(event.target.checked)} />
            Show copied text in staff evidence
          </label>
          <p style={{ marginTop: 6, color: 'var(--text-secondary)', fontSize: '.85rem' }}>
            Students see a notice before launch. Authorized staff can view and export excerpts of up to 2,000 characters.
            Complete code excerpts are compared within the exam and can be checked against a faculty reference.
            Excerpts stay on the exam server during AI review.
          </p>
        </fieldset>

        <div style={{ borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            Application & Website Restrictions
          </h3>

          <div>
            <label htmlFor="exam-blocked-apps" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Blocked Applications (Comma-separated process names)
            </label>
            <input
              id="exam-blocked-apps"
              type="text"
              className="input-field"
              value={blockedApplications}
              onChange={(e) => setBlockedApplications(e.target.value)}
              placeholder="discord.exe, telegram.exe, code.exe, cmd.exe"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div>
            <label htmlFor="exam-blocked-sites" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Blocked Websites (Comma-separated domain patterns)
            </label>
            <input
              id="exam-blocked-sites"
              type="text"
              className="input-field"
              value={blockedWebsites}
              onChange={(e) => setBlockedWebsites(e.target.value)}
              placeholder="youtube.com, chat.openai.com, gemini.google.com, stackoverflow.com"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div className="workspace-columns">
            <div>
              <label htmlFor="exam-enforcement" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Enforcement Mode
              </label>
              <select
                id="exam-enforcement"
                value={enforcementMode}
                onChange={(e) => setEnforcementMode(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: '#1E293B', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '8px', color: '#F8FAFC', colorScheme: 'dark', cursor: 'pointer', outline: 'none' }}
              >
                <option value="ALERT_AND_BLOCK" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>Alert & Block Process (Recommended)</option>
                <option value="BLOCK" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>Block Process Only</option>
                <option value="ALERT_ONLY" style={{ backgroundColor: '#1E293B', color: '#F8FAFC' }}>Alert Only (Do Not Kill Process)</option>
              </select>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '4px' }}>
                Notification Settings
              </label>
              <label style={{ fontSize: '0.8rem', color: '#D1D5DB', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <input type="checkbox" checked={notifyBlockedApp} onChange={(e) => setNotifyBlockedApp(e.target.checked)} /> Notify on blocked app detection
              </label>
              <label style={{ fontSize: '0.8rem', color: '#D1D5DB', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <input type="checkbox" checked={notifyBlockedWebsite} onChange={(e) => setNotifyBlockedWebsite(e.target.checked)} /> Notify on blocked website access
              </label>
            </div>
          </div>
        </div>

        <div style={{ borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Clock size={16} color="#8B5CF6" /> Schedule Examination Period (Indian Standard Time - IST)
          </h3>

          <div className="workspace-columns">
            <div>
              <label htmlFor="exam-start-date" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Start Date (IST) *
              </label>
              <input
                id="exam-start-date"
                type="date"
                required
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>

            <div>
              <label htmlFor="exam-start-time" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Start Time (IST) *
              </label>
              <input
                id="exam-start-time"
                type="time"
                required
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>
          </div>

          <div className="workspace-columns">
            <div>
              <label htmlFor="exam-end-date" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                End Date (IST) *
              </label>
              <input
                id="exam-end-date"
                type="date"
                required
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>

            <div>
              <label htmlFor="exam-end-time" style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                End Time (IST) *
              </label>
              <input
                id="exam-end-time"
                type="time"
                required
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', flexWrap: 'wrap', gap: '12px', marginTop: '12px' }}>
          <button type="button" className="btn-secondary" onClick={() => navigate(returnPath)}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={loading || !directory || (directory.institution_id !== "legacy" && !labId)} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={16} /> {loading ? 'Publishing Session...' : 'Create & Publish Session'}
          </button>
        </div>
      </form>
    </div>
  );
};

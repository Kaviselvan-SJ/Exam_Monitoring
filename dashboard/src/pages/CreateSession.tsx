import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, Clock, Globe, PlusCircle, ArrowLeft } from 'lucide-react';
import { createExamSession } from '../api/client';

export const CreateSession: React.FC = () => {
  const navigate = useNavigate();

  // Calculate current date and time defaults
  const now = new Date();
  const todayStr = now.toISOString().split('T')[0];
  const startHours = String(now.getHours()).padStart(2, '0');
  const startMinutes = String(now.getMinutes()).padStart(2, '0');
  const initialStartTime = `${startHours}:${startMinutes}`;

  const twoHoursLater = new Date(now.getTime() + 2 * 60 * 60 * 1000);
  const initialEndDate = twoHoursLater.toISOString().split('T')[0];
  const endHours = String(twoHoursLater.getHours()).padStart(2, '0');
  const endMinutes = String(twoHoursLater.getMinutes()).padStart(2, '0');
  const initialEndTime = `${endHours}:${endMinutes}`;

  const [sessionName, setSessionName] = useState('Python_lab_sec2_batch1');
  const [sessionCode, setSessionCode] = useState('Python_lab_sec2_batch1');
  const [examType, setExamType] = useState('Programming Lab');
  const [description, setDescription] = useState('End Semester Practical Exam - Section 2 Batch 1');
  const [examQuestion, setExamQuestion] = useState('Implement a Python program that reads a CSV file containing student records, computes the median and mean scores, and generates a normalized ranking distribution report.');
  const [startDate, setStartDate] = useState(todayStr);
  const [startTime, setStartTime] = useState(initialStartTime);
  const [endDate, setEndDate] = useState(initialEndDate);
  const [endTime, setEndTime] = useState(initialEndTime);
  const [timezone] = useState('Asia/Kolkata');
  const [blockedApplications, setBlockedApplications] = useState<string>('discord.exe, telegram.exe, code.exe, cmd.exe, powershell.exe, chrome.exe');
  const [blockedWebsites, setBlockedWebsites] = useState<string>('youtube.com, chat.openai.com, gemini.google.com, discord.com, web.whatsapp.com, stackoverflow.com');
  const [enforcementMode, setEnforcementMode] = useState<string>('ALERT_AND_BLOCK');
  const [notifyBlockedApp, setNotifyBlockedApp] = useState<boolean>(true);
  const [notifyBlockedWebsite, setNotifyBlockedWebsite] = useState<boolean>(true);
  const [notifyExamEnded, setNotifyExamEnded] = useState<boolean>(true);

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setLoading(true);

    const appList = blockedApplications.split(',').map((s) => s.trim()).filter(Boolean);
    const siteList = blockedWebsites.split(',').map((s) => s.trim()).filter(Boolean);

    try {
      await createExamSession({
        session_name: sessionName,
        session_code: sessionCode,
        exam_type: examType,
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
        exam_question: examQuestion,
      });
      navigate('/sessions');
    } catch (err: any) {
      const msg = err.response?.data?.detail || err.message || 'Failed to create exam session.';
      setErrorMessage(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '800px', margin: '0 auto' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <button className="btn-secondary" onClick={() => navigate('/sessions')} style={{ padding: '8px 12px' }}>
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
        <div style={{ padding: '14px 18px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', color: '#F87171', fontSize: '0.85rem' }}>
          {errorMessage}
        </div>
      )}

      <form className="glass-card" onSubmit={handleSubmit} style={{ padding: '32px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Session Name / Title *
            </label>
            <input
              type="text"
              required
              className="input-field"
              value={sessionName}
              onChange={(e) => {
                setSessionName(e.target.value);
                setSessionCode(e.target.value.replace(/\s+/g, '_'));
              }}
              placeholder="e.g. Python_lab_sec2_batch1"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Session Code (Unique Student Identifier) *
            </label>
            <input
              type="text"
              required
              className="input-field"
              value={sessionCode}
              onChange={(e) => setSessionCode(e.target.value)}
              placeholder="e.g. Python_lab_sec2_batch1"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Examination Type *
            </label>
            <input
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
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
            Description & Instructions
          </label>
          <textarea
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Enter candidate instructions..."
            style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
          />
        </div>

        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: '#38BDF8', marginBottom: '8px' }}>
            Assigned Exam / Lab Question (Grounding Context for AI Behavioral Assessment) *
          </label>
          <textarea
            rows={3}
            value={examQuestion}
            onChange={(e) => setExamQuestion(e.target.value)}
            placeholder="Enter the programming problem, lab question, or theoretical statement assigned to students in this session..."
            style={{ width: '100%', padding: '10px 14px', background: 'rgba(15, 23, 42, 0.7)', border: '1px solid rgba(56, 189, 248, 0.4)', borderRadius: '8px', color: '#F1F5F9', fontSize: '0.88rem' }}
          />
        </div>

        <div style={{ borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
            Application & Website Restrictions
          </h3>

          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Blocked Applications (Comma-separated process names)
            </label>
            <input
              type="text"
              className="input-field"
              value={blockedApplications}
              onChange={(e) => setBlockedApplications(e.target.value)}
              placeholder="discord.exe, telegram.exe, code.exe, cmd.exe"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
              Blocked Websites (Comma-separated domain patterns)
            </label>
            <input
              type="text"
              className="input-field"
              value={blockedWebsites}
              onChange={(e) => setBlockedWebsites(e.target.value)}
              placeholder="youtube.com, chat.openai.com, gemini.google.com, stackoverflow.com"
              style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Enforcement Mode
              </label>
              <select
                value={enforcementMode}
                onChange={(e) => setEnforcementMode(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: '#1F2937', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              >
                <option value="ALERT_AND_BLOCK">Alert & Block Process (Recommended)</option>
                <option value="BLOCK">Block Process Only</option>
                <option value="ALERT_ONLY">Alert Only (Do Not Kill Process)</option>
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

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Start Date (IST) *
              </label>
              <input
                type="date"
                required
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                Start Time (IST) *
              </label>
              <input
                type="time"
                required
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                End Date (IST) *
              </label>
              <input
                type="date"
                required
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 700, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                End Time (IST) *
              </label>
              <input
                type="time"
                required
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                style={{ width: '100%', padding: '10px 14px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', color: '#FFF' }}
              />
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '12px' }}>
          <button type="button" className="btn-secondary" onClick={() => navigate('/sessions')}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={loading} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={16} /> {loading ? 'Publishing Session...' : 'Create & Publish Session'}
          </button>
        </div>
      </form>
    </div>
  );
};

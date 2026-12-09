import React, { useEffect, useState } from 'react';
import { useParams, useSearchParams, Link } from 'react-router-dom';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { TelemetryEvent, StudentExamSession } from '../types';
import { fetchStudentTimeline, fetchStudentSessionDetails, requestError } from '../api/client';
import './StudentTimeline.css';

const filters = [
  ['ALL', 'All activity'], ['APPLICATION', 'Applications'], ['BROWSER', 'Web'],
  ['CLIPBOARD', 'Clipboard'], ['FILE', 'Files'], ['RESTRICTIONS', 'Restrictions'],
  ['SEARCH', 'Searches'], ['AI', 'AI sites'],
] as const;

const kinds: Record<string, string> = {
  WINDOW_ACTIVE: 'Window focused', WINDOW_FOCUS: 'Window focused',
  PROCESS_START: 'Application opened', PROCESS_STARTED: 'Application opened',
  PROCESS_STOP: 'Application closed', PROCESS_STOPPED: 'Application closed',
  DOMAIN_VISIT: 'Page visited', TAB_UPDATE: 'Page visited', SEARCH: 'Web search', SEARCH_QUERY: 'Web search',
  AI_TOOL_INTERACTION: 'AI service navigation', AI_DOMAIN_INTERACTION: 'AI service navigation',
  BLOCKED_APPLICATION_DETECTED: 'Restricted application', APPLICATION_BLOCKED: 'Application restriction action',
  BLOCKED_WEBSITE_ACCESS: 'Restricted website', WEBSITE_BLOCKED: 'Website restriction action',
  CLIPBOARD_COPY: 'Clipboard changed', CLIPBOARD_PASTE: 'Clipboard paste',
  FILE_CREATE: 'File created', FILE_MODIFY: 'File changed', FILE_DELETE: 'File deleted',
  FILE_RENAME: 'File renamed', STUDENT_SUBMITTED: 'Exam submitted',
};

const sources: Record<string, string> = {
  window_monitor: 'Windows', process_monitor: 'Windows', clipboard_monitor: 'Windows clipboard',
  file_monitor: 'Exam workspace', browser_extension: 'Browser extension', student_client_gui: 'Student app',
};

const appNames: Record<string, string> = {
  'chrome.exe': 'Google Chrome', 'msedge.exe': 'Microsoft Edge', 'brave.exe': 'Brave',
  'firefox.exe': 'Firefox', 'code.exe': 'Visual Studio Code', 'notepad.exe': 'Notepad',
  'explorer.exe': 'File Explorer', 'python.exe': 'Python', 'pythonw.exe': 'Python',
};

const titleCase = (key: string) => key.replace(/[_-]+/g, ' ').toLowerCase().replace(/^./, char => char.toUpperCase());

const dateFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short', year: 'numeric',
});
const timeFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
});

function activityOf(event: TelemetryEvent) {
  const data = event.data ?? {};
  const value = (...keys: string[]) => keys.map(key => data[key]).find(
    (entry): entry is string => typeof entry === 'string' && entry.trim().length > 0,
  );
  const label = kinds[event.event_type] ?? titleCase(event.event_type);
  const domain = value('domain', 'host');
  if (event.source === 'browser_extension' || domain) {
    const title = value('title', 'page_title');
    const query = value('query');
    return { label, main: title || domain || value('search_engine') || label,
      secondary: [domain && domain !== title ? domain : '', query].filter(Boolean).join(' / '), excerpt: undefined };
  }
  if (event.event_type.startsWith('CLIPBOARD_')) {
    const kind = value('content_type');
    const length = data.content_length ?? data.text_length;
    const isText = ['unicode_text', 'text'].includes(kind ?? '');
    const excerpt = value('clipboard_excerpt');
    const info = isText ? (typeof length === 'number' ? `${length} characters` : 'Text')
      : kind === 'file_list' ? (typeof length === 'number' ? `${length} file(s)` : 'Files')
      : kind === 'bitmap' ? 'Image' : 'Unknown format';
    const capture = isText && !excerpt ? ' / No text recorded' : data.text_truncated ? ' / Excerpt shortened' : '';
    return { label, main: isText ? 'Clipboard text' : 'Clipboard content', secondary: info + capture, excerpt };
  }
  if (event.event_type.startsWith('FILE_')) {
    const path = value('relative_path', 'path');
    const file = value('filename', 'file_name');
    return { label, main: file || path || label, secondary: path !== file ? path : undefined, excerpt: undefined };
  }
  const process = value('application', 'process_name', 'app_name');
  const app = process && (appNames[process.toLowerCase()] ?? process);
  const window = value('window_title');
  return { label, main: window || app || label, secondary: window ? app : undefined, excerpt: undefined };
}

function TimelineRow({ event }: { event: TelemetryEvent }) {
  const activity = activityOf(event);
  const observed = new Date(event.timestamp);
  const validDate = !Number.isNaN(observed.getTime());
  const technical = Object.entries(event.data ?? {}).filter(([key]) => key !== 'clipboard_excerpt');
  const restricted = /^(BLOCKED_|APPLICATION_BLOCKED|WEBSITE_BLOCKED)/.test(event.event_type);
  return <tr>
    <td className="timeline-time">
      <time dateTime={event.timestamp}>
        <strong>{validDate ? timeFormat.format(observed) : event.timestamp}</strong>
        {validDate && <span>{dateFormat.format(observed)}</span>}
      </time>
    </td>
    <td className="timeline-activity">
      <strong>{activity.main}</strong>
      {activity.secondary && <span>{activity.secondary}</span>}
      {activity.excerpt && <pre className="timeline-excerpt" tabIndex={0} aria-label="Copied text excerpt">{activity.excerpt}</pre>}
    </td>
    <td><span className={`timeline-kind${restricted ? ' timeline-kind-restricted' : ''}`}>{activity.label}</span>
      <span className="timeline-source">{sources[event.source] ?? titleCase(event.source)}</span>
    </td>
    <td className="timeline-technical">
      <details>
        <summary>Event details</summary>
        <dl>
          <dt>Event ID</dt><dd><code>{event.event_id}</code></dd>
          {technical.map(([key, content]) => <React.Fragment key={key}>
            <dt>{titleCase(key)}</dt>
            <dd>{typeof content === 'string' ? content : JSON.stringify(content) ?? 'Unavailable'}</dd>
          </React.Fragment>)}
        </dl>
      </details>
    </td>
  </tr>;
}

export const StudentTimeline: React.FC = () => {
  const { sessionId, studentId } = useParams<{ sessionId: string; studentId: string }>();
  const [search] = useSearchParams();
  const citationKey = search.toString();
  const cited = search.getAll('event');
  const count = 100;

  const [student, setStudent] = useState<StudentExamSession | null>(null);
  const [events, setEvents] = useState<TelemetryEvent[]>([]);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);
  const [filterType, setFilterType] = useState('ALL');
  const [requestErrorMessage, setRequestErrorMessage] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [cursors, setCursors] = useState<{ time: string; id: string }[]>([]);
  const cursor = cursors[cursors.length - 1];

  useEffect(() => {
    if (!sessionId || !studentId) return;
    const controller = new AbortController();
    setLoading(true);
    setRequestErrorMessage('');
    const params = new URLSearchParams(citationKey);
    params.set('limit', String(count + 1));
    if (!params.has('event')) params.set('order', 'desc');
    if (!params.has('event') && filterType !== 'ALL') params.set('category', filterType);
    if (!params.has('event') && cursor) {
      params.set('after_time', cursor.time);
      params.set('after_event', cursor.id);
    }
    Promise.all([fetchStudentSessionDetails(sessionId, studentId),
      fetchStudentTimeline(sessionId, studentId, params, controller.signal)])
      .then(([details, observations]) => {
        if (!controller.signal.aborted) { setStudent(details); setEvents(observations.slice(0, count)); setHasNext(observations.length > count); }
      }).catch(error => {
        if (!controller.signal.aborted) {
          setEvents([]);
          setHasNext(false);
          setRequestErrorMessage(requestError(error, 'Observations could not be loaded.'));
        }
      }).finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [sessionId, studentId, citationKey, filterType, cursor, refresh]);
  useEffect(() => setCursors([]), [sessionId, studentId, citationKey]);
  const rosterPath = `/sessions/${sessionId}`;
  const name = student?.name ?? student?.student_name;

  return (
    <section className="workspace-stack student-timeline" aria-labelledby="student-timeline-title">
      <header className="workspace-header">
        <div>
          <Link to={rosterPath} className="timeline-back"><ArrowLeft size={16} /> Exam roster</Link>
          <h1 id="student-timeline-title">Student activity</h1>
          <p>{[name, student?.roll_number, student?.session_name].filter(Boolean).join(' / ')}</p>
        </div>
        <button className="btn-secondary" disabled={loading} onClick={() => setRefresh(value => value + 1)}>
          <RefreshCw size={14} /> Refresh
        </button>
      </header>

      {cited.length ? <p>Showing cited observations. <Link to={`${rosterPath}/students/${studentId}/timeline`}>Show all activity</Link></p>
        : <div className="timeline-filters" aria-label="Activity category">
          {filters.map(([id, label]) => <button type="button" key={id} disabled={loading && filterType === id} aria-pressed={filterType === id}
            onClick={() => { setFilterType(id); setCursors([]); }}>{label}</button>)}
        </div>}

      {loading ? <p role="status" className="timeline-state">Loading activity...</p>
        : requestErrorMessage ? <p role="alert" className="inline-error">{requestErrorMessage}</p>
          : events.length === 0 ? <p className="timeline-state">No activity matches this selection.</p>
            : <div className="table-wrap timeline-wrap">
              <table className="workspace-table timeline-table">
                <thead><tr><th scope="col">Time (IST)</th><th scope="col">Activity</th>
                  <th scope="col">Event and source</th><th scope="col">Evidence metadata</th></tr></thead>
                <tbody>{events.map(event => <TimelineRow key={event.event_id} event={event} />)}</tbody>
              </table>
            </div>}

      {!cited.length && (cursors.length > 0 || hasNext) && <div className="workspace-controls">
        <button className="btn-secondary" disabled={!cursors.length || loading}
          onClick={() => setCursors(previous => previous.slice(0, -1))}>Previous</button>
        <button className="btn-secondary" disabled={!hasNext || loading} onClick={() => {
          const last = events[events.length - 1];
          if (last) setCursors(previous => [...previous, { time: last.timestamp, id: last.event_id }]);
        }}>Next</button>
      </div>}
    </section>
  );
};

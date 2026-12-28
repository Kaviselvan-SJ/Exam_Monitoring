const DEFAULT_POPUP_API_ENDPOINT = 'http://127.0.0.1:8000/api/v1/events';
const connectionKeys = [
  'monitoringActive', 'participationToken', 'studentId', 'sessionId', 'apiEndpoint',
  'eventsCount', 'lostEvents', 'scheduledStop', 'heartbeatFailed',
];

const form = document.querySelector<HTMLFormElement>('#pairForm')!;
const endpoint = document.querySelector<HTMLInputElement>('#apiEndpoint')!;
const credential = document.querySelector<HTMLInputElement>('#pairingToken')!;
const pairButton = document.querySelector<HTMLButtonElement>('#pairButton')!;
const disconnectButton = document.querySelector<HTMLButtonElement>('#disconnectButton')!;
const serverSettings = document.querySelector<HTMLDetailsElement>('#serverSettings')!;
const activeSession = document.getElementById('activeSession')!;
const statusText = document.getElementById('statusText')!;
const statusDot = document.getElementById('statusDot')!;
const errorText = document.getElementById('errorText')!;
let expirationTimer: number | undefined;
let busy = false;

function showError(message = '') {
  errorText.textContent = message;
  errorText.hidden = !message;
}

async function refreshConnection() {
  const state = await chrome.storage.local.get(null);
  const records = Object.entries(state).filter(([key, record]) => key.startsWith('capture-event:')
    && record.event.session_id === state.sessionId && record.event.student_id === state.studentId);
  const rejected = records.filter(([, record]) => record.rejected).length;
  const expired = state.monitoringActive && Date.now() >= state.scheduledStop;
  const active = Boolean(state.monitoringActive && state.participationToken && !expired);
  clearTimeout(expirationTimer);
  if (active && Number.isFinite(state.scheduledStop)) {
    expirationTimer = window.setTimeout(updateConnection, Math.min(state.scheduledStop - Date.now(), 2_147_483_647));
  }
  const warning = active && (state.heartbeatFailed || rejected || state.lostEvents);
  statusDot.dataset.warning = String(Boolean(warning));
  statusText.textContent = warning ? (state.heartbeatFailed ? 'Server unreachable - retrying' : 'Capture needs attention')
    : active ? 'Monitoring active' : expired ? 'Monitoring ended' : 'Browser not paired';
  statusDot.dataset.active = String(active);
  form.hidden = active;
  disconnectButton.hidden = !active;
  activeSession.hidden = !active;
  if (!endpoint.value) endpoint.value = state.apiEndpoint || DEFAULT_POPUP_API_ENDPOINT;

  document.getElementById('examName')!.textContent = state.examName || 'Exam session';
  document.getElementById('studentLabel')!.textContent = state.rollNumber ? 'Roll number' : 'Student ID';
  document.getElementById('studentId')!.textContent = state.rollNumber || state.studentId || '';
  document.getElementById('endTime')!.textContent = state.scheduledStop
    ? new Date(state.scheduledStop).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Unavailable';
  document.getElementById('pendingCount')!.textContent = String(records.length - rejected);
  document.getElementById('sessionId')!.textContent = state.sessionId || '';
  document.getElementById('eventsCount')!.textContent = String(state.eventsCount || 0);
  document.getElementById('lostEvents')!.textContent = String(state.lostEvents || 0);
  document.getElementById('lostRow')!.hidden = !state.lostEvents;
  document.getElementById('deliveryText')!.textContent = rejected
    ? `${rejected} saved records need staff attention. ${records.length - rejected} awaiting delivery.`
    : records.length ? `${records.length} saved on this PC and awaiting the exam server.`
      : !active ? '' : state.heartbeatFailed ? 'Monitoring continues locally. Check your network connection.'
        : state.eventsCount ? 'All browser events synced.' : 'Waiting for the first web page. Internal browser pages are skipped.';
}

function updateConnection() {
  void refreshConnection().catch(() => {
    statusText.textContent = 'Connection status unavailable';
    showError('Reopen the extension to check your exam connection.');
  });
}

chrome.storage.onChanged.addListener((changes, area) => {
  if (area === 'local' && Object.keys(changes).some(key =>
    connectionKeys.includes(key) || key.startsWith('capture-event:'))) updateConnection();
});

endpoint.addEventListener('invalid', () => { serverSettings.open = true; });

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (busy) return;
  showError();
  busy = true;
  pairButton.disabled = true;
  pairButton.textContent = 'Pairing…';
  try {
    const url = new URL(endpoint.value.trim());
    const loopback = ['localhost', '127.0.0.1'].includes(url.hostname) && url.port === '8000';
    if ((url.protocol !== 'https:' && !(loopback && url.protocol === 'http:'))
        || url.username || url.password || url.search || url.hash || !url.pathname.endsWith('/events')) {
      serverSettings.open = true;
      throw new Error('Enter the approved events URL. Use HTTPS for remote servers.');
    }
    const token = credential.value.trim();
    if (!token) throw new Error('Paste the pairing credential from the Windows exam client.');
    if (url.protocol === 'https:' && !await chrome.permissions.request({ origins: [url.origin + '/*'] })) {
      throw new Error('Allow access to the exam server to pair this browser.');
    }
    const response = await fetch(url.href + '/context', {
      headers: { Authorization: 'Bearer ' + token }, signal: AbortSignal.timeout(8000), redirect: 'error',
    }).catch(() => {
      throw new Error('Could not reach the exam server. Check the endpoint and try again.');
    });
    if (!response.ok) {
      if (response.status === 409) throw new Error('This exam is closed to browser monitoring.');
      throw new Error(response.status >= 500 ? 'The exam server is unavailable. Try again shortly.'
        : 'The exam server rejected the credential. Copy a current credential from the Windows exam client.');
    }
    const context = await response.json().catch(() => null);
    const remaining = Date.parse(context?.exam_end_time_iso) - Date.parse(context?.server_time_iso);
    if (!context || typeof context.capture_upload_token !== 'string'
        || typeof context.student_id !== 'string' || !context.student_id
        || typeof context.session_id !== 'string' || !context.session_id || !Number.isFinite(remaining)) {
      throw new Error('The exam server returned an invalid pairing response.');
    }
    if (remaining <= 0) throw new Error('This exam has ended.');
    const pairedAt = Date.now();
    await chrome.storage.local.set({
      monitoringActive: true, participationToken: token, apiEndpoint: url.href,
      captureUploadToken: context.capture_upload_token, clockOffset: Date.parse(context.server_time_iso) - pairedAt,
      studentId: context.student_id, sessionId: context.session_id, heartbeatFailed: false,
      rollNumber: context.roll_number || '', examName: context.exam_name || '',
      blockedWebsites: context.blocked_websites, enforcementMode: context.enforcement_mode,
      eventsCount: 0, lostEvents: 0, scheduledStop: pairedAt + remaining,
    });
    credential.value = '';
    serverSettings.open = false;
  } catch (error) {
    showError(error instanceof Error ? error.message : 'Pairing failed. Try again.');
  } finally {
    busy = false;
    pairButton.disabled = false;
    pairButton.textContent = 'Pair browser';
  }
});

disconnectButton.addEventListener('click', async () => {
  if (busy) return;
  showError();
  busy = true;
  disconnectButton.disabled = true;
  try {
    await chrome.storage.local.remove(['monitoringActive', 'participationToken', 'captureUploadToken']);
  } catch {
    showError('Could not disconnect the browser. Try again.');
  } finally {
    busy = false;
    disconnectButton.disabled = false;
  }
});

updateConnection();

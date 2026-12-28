interface TelemetryEvent {
  event_id: string;
  timestamp: string;
  student_id: string;
  session_id: string;
  event_type: 'DOMAIN_VISIT' | 'SEARCH' | 'AI_TOOL_INTERACTION' | 'BLOCKED_WEBSITE_ACCESS';
  source: 'browser_extension';
  data: Record<string, any>;
}

const DEFAULT_BG_API_ENDPOINT = 'http://127.0.0.1:8000/api/v1/events';

const AI_TOOL_DOMAINS = [
  'chatgpt.com',
  'chat.openai.com',
  'gemini.google.com',
  'claude.ai',
  'perplexity.ai',
  'poe.com',
  'copilot.microsoft.com',
  'deepseek.com',
];

const SEARCH_ENGINES: Record<string, { name: string; param: string }> = {
  'google.com': { name: 'Google', param: 'q' },
  'bing.com': { name: 'Bing', param: 'q' },
  'duckduckgo.com': { name: 'DuckDuckGo', param: 'q' },
  'yahoo.com': { name: 'Yahoo', param: 'p' },
  'ecosia.org': { name: 'Ecosia', param: 'q' },
  'baidu.com': { name: 'Baidu', param: 'wd' },
};

function generateEventId(): string {
  return crypto.randomUUID();
}

function parseTabMetadata(rawUrl: string, title?: string) {
  if (!rawUrl || rawUrl.startsWith('chrome://') || rawUrl.startsWith('edge://') || rawUrl.startsWith('about:')) {
    return null;
  }

  try {
    const parsedUrl = new URL(rawUrl);
    if (parsedUrl.protocol !== "https:" && parsedUrl.protocol !== "http:") return null;
    const hostname = parsedUrl.hostname.toLowerCase().replace(/^www\./, '').replace(/\.$/, '');

    const isAiTool = AI_TOOL_DOMAINS.some((domain) => hostname === domain || hostname.endsWith("." + domain));

    let searchEngine: string | undefined = undefined;
    let searchParam: string | undefined = undefined;

    for (const [engineDomain, info] of Object.entries(SEARCH_ENGINES)) {
      if (hostname === engineDomain || hostname.endsWith("." + engineDomain)) {
        searchEngine = info.name;
        searchParam = info.param;
        break;
      }
    }

    let query: string | undefined = undefined;
    if (searchParam) {
      const qVal = parsedUrl.searchParams.get(searchParam);
      if (qVal && qVal.trim().length > 0) {
        query = qVal.trim();
      }
    }

    return {
      isSearch: Boolean(searchEngine && query),
      searchEngine,
      query,
      domain: hostname,
      title: title || '',
      isAiTool,
    };
  } catch (error) {
    return null;
  }
}

const BROWSER_HEARTBEAT = 'exam-browser-heartbeat';
const CAPTURE_KEY_PREFIX = 'capture-event:';
let capture = Promise.resolve();
let upload: Promise<void> | undefined;
let newCapturePending = false;

interface StoredCapture {
  event: TelemetryEvent;
  apiEndpoint: string;
  token: string;
  rejected?: number;
}

async function reportHeartbeat(token: string, failed: boolean) {
  const current = await chrome.storage.local.get(['participationToken', 'heartbeatFailed']);
  if (current.participationToken === token && current.heartbeatFailed !== failed) {
    await chrome.storage.local.set({ heartbeatFailed: failed });
  }
}

async function browserHeartbeat() {
  const state = await chrome.storage.local.get(null);
  if (!state.participationToken) return;
  const records = Object.entries(state).filter(([key, record]) => key.startsWith(CAPTURE_KEY_PREFIX)
    && record.event.session_id === state.sessionId && record.event.student_id === state.studentId);
  const rejected = records.filter(([, record]) => record.rejected).length;
  try {
    const response = await fetch(state.apiEndpoint + '/heartbeat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + state.participationToken },
      body: JSON.stringify({ exam_session_id: state.sessionId, student_id: state.studentId,
        source: 'browser', lost_events: state.lostEvents || 0,
        pending_events: records.length - rejected, rejected_events: rejected }),
      signal: AbortSignal.timeout(4000), redirect: 'error',
    });
    const terminal = response.ok && await response.json().then(data =>
      ['ENDED', 'CANCELLED'].includes(data.session_status) || data.message === 'SUBMITTED',
    );
    if (terminal || [401, 403].includes(response.status)) {
      const { participationToken } = await chrome.storage.local.get('participationToken');
      if (participationToken === state.participationToken) {
        await chrome.storage.local.remove(['participationToken', 'monitoringActive', 'captureUploadToken']);
      }
    } else {
      await reportHeartbeat(state.participationToken, !response.ok);
    }
  } catch {
    await reportHeartbeat(state.participationToken, true);
  }
}

chrome.alarms.onAlarm.addListener(alarm => {
  if (alarm.name === BROWSER_HEARTBEAT) {
    void browserHeartbeat();
    void flushCapture();
  }
});
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === 'local' && changes.participationToken?.newValue) {
    chrome.alarms.create(BROWSER_HEARTBEAT, { periodInMinutes: 0.5 });
    void browserHeartbeat();
    void captureCurrentTab();
  }
});
async function captureCurrentTab() {
  try {
    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    if (tab?.url && tab.status === 'complete') queueTabEvent(tab);
  } catch {
    // No active window. The next tab event will resume capture.
  }
}

chrome.runtime.onStartup.addListener(() => {
  chrome.alarms.create(BROWSER_HEARTBEAT, { periodInMinutes: 0.5 });
  void browserHeartbeat();
  void flushCapture();
});

function flushCapture() {
  // Events saved during an in-flight request are absent from its storage snapshot.
  upload ??= (async () => {
    do {
      newCapturePending = false;
      await deliverCapture();
    } while (newCapturePending);
  })().finally(() => { upload = undefined; });
  return upload;
}

async function deliverCapture() {
  try {
    const state = await chrome.storage.local.get(null);
    for (const key of Object.keys(state)) {
      if (!key.startsWith(CAPTURE_KEY_PREFIX)) continue;
      const record: StoredCapture = state[key];
      if (record.rejected) continue;
      const response = await fetch(record.apiEndpoint + '/capture', {
        method: 'POST', redirect: 'error', signal: AbortSignal.timeout(3000),
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + record.token },
        body: JSON.stringify(record.event),
      });
      if ([400, 401, 403, 409, 422].includes(response.status)) {
        await chrome.storage.local.set({ [key]: { ...record, rejected: response.status } });
        continue;
      }
      if (!response.ok) break;
      const receipt = await response.json();
      if (receipt.event_id !== record.event.event_id || !['success', 'duplicate'].includes(receipt.status)) break;
      await chrome.storage.local.remove(key);
      const active = await chrome.storage.local.get(['sessionId', 'studentId', 'eventsCount']);
      if (active.sessionId === record.event.session_id && active.studentId === record.event.student_id) {
        await chrome.storage.local.set({ eventsCount: (active.eventsCount || 0) + 1 });
      }
    }
  } catch {
    // A failed request or lost acknowledgment leaves the record in local storage.
  }
}

async function saveCapture(event: TelemetryEvent, apiEndpoint: string, token: string) {
  try {
    await chrome.storage.local.set({ [CAPTURE_KEY_PREFIX + event.event_id]: { event, apiEndpoint, token } });
    newCapturePending = true;
    void flushCapture();
    return true;
  } catch (error) {
    const state = await chrome.storage.local.get('lostEvents');
    await chrome.storage.local.set({ lostEvents: (state.lostEvents || 0) + 1 });
    console.error('Could not save browser evidence locally', error);
    return false;
  }
}

const lastNavigation = new Map<number, string>();
function forgetNavigation(tabId: number) {
  capture = capture.then(() => { lastNavigation.delete(tabId); });
}
chrome.tabs.onRemoved.addListener(forgetNavigation);

function queueTabEvent(tab: chrome.tabs.Tab) {
  const observedAt = Date.now();
  capture = capture.then(() => handleTabEvent(tab, observedAt)).catch(error => {
    console.warn('Browser event processing failed', error);
  });
}

async function handleTabEvent(tab: chrome.tabs.Tab, observedAt = Date.now()) {
  if (!tab.url) return;

  const result = await chrome.storage.local.get(['monitoringActive', 'studentId', 'sessionId', 'apiEndpoint', 'blockedWebsites', 'participationToken', 'captureUploadToken', 'enforcementMode', 'scheduledStop', 'clockOffset']);
    const isActive = result.monitoringActive ?? false;
    if (!isActive) {
      return;
    }

    const { studentId, sessionId, participationToken, captureUploadToken } = result;
    if (!studentId || !sessionId || !participationToken || !captureUploadToken || observedAt >= result.scheduledStop) return;
    const apiEndpoint = result.apiEndpoint || DEFAULT_BG_API_ENDPOINT;
    const timestamp = new Date(observedAt + (result.clockOffset || 0)).toISOString();
    if (tab.id !== undefined) {
      const key = participationToken + ' ' + tab.url;
      if (lastNavigation.get(tab.id) === key) return;
    }
    const blockedWebsites: string[] = result.blockedWebsites || [];

    const parsed = parseTabMetadata(tab.url!, tab.title);
    if (!parsed) {
      return;
    }

    // Check domain interception against blockedWebsites
    const currentDomain = parsed.domain.toLowerCase();
    const isSiteBlocked = blockedWebsites.some(value => {
      const domain = value.trim().toLowerCase().replace(/^www\./, '').replace(/\.$/, '');
      return currentDomain === domain || currentDomain.endsWith('.' + domain);
    });

    if (isSiteBlocked && tab.id !== undefined) {
      const blockedEvent: TelemetryEvent = {
        event_id: generateEventId(),
        timestamp,
        student_id: studentId,
        session_id: sessionId,
        event_type: 'BLOCKED_WEBSITE_ACCESS',
        source: 'browser_extension',
        data: {
          domain: parsed.domain,
          title: parsed.title,
          status: result.enforcementMode === 'ALERT_ONLY' ? 'DETECTED' : 'REDIRECT_REQUESTED',
        },
      };
      if (await saveCapture(blockedEvent, apiEndpoint, captureUploadToken)) {
        lastNavigation.set(tab.id, participationToken + ' ' + tab.url);
      }
      if (result.enforcementMode === 'ALERT_ONLY') return;
      const currentTab = await chrome.tabs.get(tab.id);
      if (currentTab.url === tab.url) {
        await chrome.tabs.update(tab.id, { url: chrome.runtime.getURL('src/restricted.html') });
      }
      return;
    }

    let eventType: TelemetryEvent['event_type'] = 'DOMAIN_VISIT';
    if (parsed.isAiTool) {
      eventType = 'AI_TOOL_INTERACTION';
    } else if (parsed.isSearch) {
      eventType = 'SEARCH';
    }

    const telemetryEvent: TelemetryEvent = {
      event_id: generateEventId(),
      timestamp,
      student_id: studentId,
      session_id: sessionId,
      event_type: eventType,
      source: 'browser_extension',
      data: {
        domain: parsed.domain,
        title: parsed.title,
        ...(parsed.searchEngine && { search_engine: parsed.searchEngine }),
        ...(parsed.query && { query: parsed.query }),
        is_ai_tool: parsed.isAiTool || false,
      },
    };

    if (await saveCapture(telemetryEvent, apiEndpoint, captureUploadToken) && tab.id !== undefined) {
      lastNavigation.set(tab.id, participationToken + ' ' + tab.url);
    }
}

// Tab navigation listener
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status === 'loading') forgetNavigation(tabId);
  if ((changeInfo.status === 'complete' || (changeInfo.url && tab.status === 'complete')) && tab.url) {
    queueTabEvent(tab);
  }
});

// Active tab switch listener
chrome.tabs.onActivated.addListener((activeInfo) => {
  void chrome.tabs.get(activeInfo.tabId).then(tab => {
    if (tab.status === 'complete' && tab.url) queueTabEvent(tab);
  }).catch(() => { /* Tab closed before lookup. */ });
});


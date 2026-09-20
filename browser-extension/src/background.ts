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
  return 'EVT-EXT-' + Math.random().toString(36).substring(2, 9).toUpperCase();
}

function parseTabMetadata(rawUrl: string, title?: string) {
  if (!rawUrl || rawUrl.startsWith('chrome://') || rawUrl.startsWith('edge://') || rawUrl.startsWith('about:')) {
    return null;
  }

  try {
    const parsedUrl = new URL(rawUrl);
    const hostname = parsedUrl.hostname.toLowerCase().replace(/^www\./, '');

    const isAiTool = AI_TOOL_DOMAINS.some((domain) => hostname.includes(domain));

    let searchEngine: string | undefined = undefined;
    let searchParam: string | undefined = undefined;

    for (const [engineDomain, info] of Object.entries(SEARCH_ENGINES)) {
      if (hostname.includes(engineDomain)) {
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

async function sendTelemetryEvent(event: TelemetryEvent, apiEndpoint: string): Promise<boolean> {
  try {
    const response = await fetch(apiEndpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': 'dev-secret-api-key',
      },
      body: JSON.stringify(event),
    });
    return response.ok;
  } catch (error) {
    console.warn('[Exam Monitoring Extension] Telemetry dispatch warning:', error);
    return false;
  }
}

async function handleTabEvent(tab: chrome.tabs.Tab) {
  if (!tab.url) return;

  chrome.storage.local.get(['monitoringActive', 'studentId', 'sessionId', 'apiEndpoint', 'blockedWebsites'], async (result) => {
    const isActive = result.monitoringActive ?? false;
    if (!isActive) {
      return;
    }

    const studentId = result.studentId || '23CSE101';
    const sessionId = result.sessionId || 'CS101_LIVE';
    const apiEndpoint = result.apiEndpoint || DEFAULT_BG_API_ENDPOINT;
    const blockedWebsites: string[] = result.blockedWebsites || [];

    const parsed = parseTabMetadata(tab.url!, tab.title);
    if (!parsed) {
      return;
    }

    // Check domain interception against blockedWebsites
    const currentDomain = parsed.domain.toLowerCase();
    const isSiteBlocked = blockedWebsites.some((b) => currentDomain.includes(b.toLowerCase()) || b.toLowerCase().includes(currentDomain));

    if (isSiteBlocked && tab.id) {
      const blockedEvent: TelemetryEvent = {
        event_id: generateEventId(),
        timestamp: new Date().toISOString(),
        student_id: studentId,
        session_id: sessionId,
        event_type: 'BLOCKED_WEBSITE_ACCESS',
        source: 'browser_extension',
        data: {
          domain: parsed.domain,
          url: tab.url,
          title: parsed.title,
          status: 'BLOCKED_ACCESS_ATTEMPT',
        },
      };
      await sendTelemetryEvent(blockedEvent, apiEndpoint);

      const warningHtml = `data:text/html,<html><head><title>Access Restricted</title></head><body style="background:%230F172A;color:%23FFF;font-family:sans-serif;text-align:center;padding-top:100px;">
        <h1 style="color:%23EF4444;font-size:2.5rem;">🔒 Access Restricted</h1>
        <p style="font-size:1.2rem;color:%239CA3AF;">The domain <strong>${parsed.domain}</strong> is restricted for this examination session.</p>
        <p style="font-size:0.9rem;color:%23F59E0B;">This violation event has been logged for faculty proctor review.</p>
      </body></html>`;
      chrome.tabs.update(tab.id, { url: warningHtml });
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
      timestamp: new Date().toISOString(),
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

    const sent = await sendTelemetryEvent(telemetryEvent, apiEndpoint);
    if (sent) {
      chrome.storage.local.get(['eventsCount'], (res) => {
        const currentCount = res.eventsCount || 0;
        chrome.storage.local.set({ eventsCount: currentCount + 1 });
      });
    }
  });
}

// Tab navigation listener
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status === 'complete' && tab.url) {
    handleTabEvent(tab);
  }
});

// Active tab switch listener
chrome.tabs.onActivated.addListener((activeInfo) => {
  chrome.tabs.get(activeInfo.tabId, (tab) => {
    if (tab && tab.url) {
      handleTabEvent(tab);
    }
  });
});


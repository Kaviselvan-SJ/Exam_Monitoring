export const DEFAULT_CONFIG = {
  apiEndpoint: 'http://127.0.0.1:8000/api/v1/events',
  defaultStudentId: 'STU-STUDENT-001',
  defaultSessionId: 'SESSION-EXAM-ACTIVE',
};

export const AI_TOOL_DOMAINS = [
  'chatgpt.com',
  'chat.openai.com',
  'claude.ai',
  'perplexity.ai',
  'gemini.google.com',
  'copilot.microsoft.com',
  'poe.com',
];

export const SEARCH_ENGINES: Record<string, { name: string; param: string }> = {
  'google.com': { name: 'Google', param: 'q' },
  'bing.com': { name: 'Bing', param: 'q' },
  'duckduckgo.com': { name: 'DuckDuckGo', param: 'q' },
  'yahoo.com': { name: 'Yahoo', param: 'p' },
  'baidu.com': { name: 'Baidu', param: 'wd' },
  'yandex.com': { name: 'Yandex', param: 'text' },
  'youtube.com': { name: 'YouTube', param: 'search_query' },
  'github.com': { name: 'GitHub', param: 'q' },
  'stackoverflow.com': { name: 'StackOverflow', param: 'q' },
};

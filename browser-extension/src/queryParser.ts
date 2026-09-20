import { SearchQueryInfo } from './types';
import { AI_TOOL_DOMAINS, SEARCH_ENGINES } from './config';

export function parseTabMetadata(rawUrl: string, title?: string): SearchQueryInfo | null {
  if (!rawUrl || rawUrl.startsWith('chrome://') || rawUrl.startsWith('edge://') || rawUrl.startsWith('about:')) {
    return null;
  }

  try {
    const parsedUrl = new URL(rawUrl);
    const hostname = parsedUrl.hostname.toLowerCase().replace(/^www\./, '');

    // Check if domain is an AI Tool domain
    const isAiTool = AI_TOOL_DOMAINS.some((domain) => hostname.includes(domain));

    // Check if domain is a search engine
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

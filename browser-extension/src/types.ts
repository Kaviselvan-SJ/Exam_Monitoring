export type EventType = 'SEARCH' | 'DOMAIN_VISIT' | 'AI_TOOL_INTERACTION' | 'EXTENSION_TOGGLE' | 'BLOCKED_WEBSITE_ACCESS' | 'WEBSITE_BLOCKED';


export interface TelemetryEvent {
  event_id: string;
  timestamp: string;
  student_id: string;
  session_id: string;
  event_type: EventType;
  source: 'browser_extension';
  data: Record<string, any>;
}

export interface ExtensionState {
  monitoringActive: boolean;
  studentId: string;
  sessionId: string;
  apiEndpoint: string;
  eventsCount: number;
}

export interface SearchQueryInfo {
  isSearch: boolean;
  searchEngine?: string;
  query?: string;
  domain: string;
  title?: string;
  isAiTool?: boolean;
}

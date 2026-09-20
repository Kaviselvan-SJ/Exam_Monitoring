// Purged: All dashboard telemetry and metrics are strictly fetched from live backend database endpoints.
import { TelemetryEvent } from '../types';

export interface SessionSummary {
  session_id: string;
  student_id: string;
  exam_id: string;
  start_time: string;
  end_time?: string;
  is_active: boolean;
  risk_score: number;
  risk_level: string;
  ml_predicted_label: string;
  status: string;
  total_events: number;
}

export interface DashboardMetrics {
  total_sessions: number;
  normal_sessions: number;
  review_required_sessions: number;
  high_risk_sessions: number;
}

export const MOCK_SESSIONS: SessionSummary[] = [];
export const MOCK_METRICS: DashboardMetrics = {
  total_sessions: 0,
  normal_sessions: 0,
  review_required_sessions: 0,
  high_risk_sessions: 0,
};
export const MOCK_EVENTS: Record<string, TelemetryEvent[]> = {};

export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH';
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'REVIEW';
export type ExamSessionStatus = 'UPCOMING' | 'ACTIVE' | 'ENDED' | 'CANCELLED';
export type StudentMonitoringStatus = 'NOT_JOINED' | 'LOGGED_IN' | 'MONITORING' | 'DEGRADED' | 'SUBMITTED' | 'DISCONNECTED' | 'SESSION_ENDED';
export type ReviewStatus = 'UNREVIEWED' | 'UNDER_REVIEW' | 'REVIEWED' | 'CLEARED' | 'FLAGGED_FOR_FURTHER_REVIEW';

export interface Indicator {
  type: string;
  severity: SeverityLevel;
  description: string;
}

export interface Lab {
  lab_id: string;
  name: string;
  staff_ids: string[];
}

export interface LabDirectory {
  institution_id: string;
  institution_name: string;
  labs: Lab[];
}

export interface ExamSession {
  institution_id: string;
  lab_id?: string | null;
  lab_name?: string | null;
  session_id: string;
  session_code: string;
  session_name: string;
  exam_type: string;
  description?: string;
  start_time_iso: string;
  end_time_iso: string;
  start_time_ist: string;
  end_time_ist: string;
  start_date: string;
  start_time: string;
  end_date: string;
  end_time: string;
  timezone: string;
  status: ExamSessionStatus;
  created_by_faculty_id: string;
  total_students: number;
  active_students: number;
  requires_review: number;
  high_risk_signals: number;
  actual_end_time?: string;
  ended_by?: string;
  end_reason?: string;
  blocked_applications?: string[];
  blocked_websites?: string[];
  enforcement_mode?: string;
  notify_on_blocked_app?: boolean;
  notify_on_blocked_website?: boolean;
  notify_on_exam_ended?: boolean;
  capture_clipboard_text?: boolean;
  exam_question?: string;
}

export interface StudentExamSession {
  session_name?: string;
  student_name?: string;
  student_id: string;
  roll_number: string;
  name: string;
  monitoring_session_id: string;
  login_time?: string;
  monitoring_status: StudentMonitoringStatus;
  browser_last_seen?: string;
  capture_health?: {
    desktop?: { ready_sensors: string[]; lost_events: number };
    browser_lost_events?: number;
    delivery?: Partial<Record<'desktop' | 'browser', { pending: number; rejected: number }>>;
  };
  last_heartbeat?: string;
  events_count: number;
  risk_score: number | null;
  risk_level: RiskLevel | null;
  ml_predicted_label: string;
  review_status: ReviewStatus;
  review_notes?: string;
}

export interface CreateExamSessionPayload {
  lab_id?: string;
  session_name: string;
  session_code: string;
  exam_type: string;
  description?: string;
  start_date: string;
  start_time: string;
  end_date: string;
  end_time: string;
  timezone: string;
  blocked_applications?: string[];
  blocked_websites?: string[];
  enforcement_mode?: string;
  notify_on_blocked_app?: boolean;
  notify_on_blocked_website?: boolean;
  notify_on_exam_ended?: boolean;
  capture_clipboard_text?: boolean;
  exam_question?: string;
}

export interface NotificationItem {
  id: string;
  event_type: string;
  session_id: string;
  student_id: string;
  roll_number: string;
  student_name: string;
  timestamp: string;
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'INFORMATIONAL';
  message: string;
  read: boolean;
  data?: Record<string, any>;
}

export interface TelemetryEvent {
  event_id: string;
  session_id: string;
  student_id?: string;
  timestamp: string;
  event_type: string;
  source: string;
  data: Record<string, any>;
  created_at?: string;
}

export interface ReviewSummary {
  headline: string;
  reason: string;
  action: string;
  priority: string;
  score: number;
  rules_only: boolean;
}

export interface StudentAnalysisResult {
  review_summary?: ReviewSummary | null;
  ml_anomaly_threshold?: number | null;
  ml_is_anomaly?: boolean | null;
  score_components?: {
    classifier: number; anomaly: number; indicators: number; weighted: number; rule_floor: number;
  } | null;
  features?: Record<string, number | string>;
  analysis_status: 'READY' | 'NO_EVIDENCE' | 'UNAVAILABLE';
  ml_status: 'AVAILABLE' | 'UNAVAILABLE' | 'NOT_RUN';
  risk_score: number | null;
  risk_level: string | null;
  ml_predicted_label: string | null;
  ml_probabilities: Record<string, number> | null;
  ml_anomaly_score: number | null;
  model_version: string | null;
  monitoring_status: StudentMonitoringStatus;
  coverage: { received: number; analyzed: number; lifecycle?: number; excluded?: number };
  indicators: { type: string; severity: string; description: string; evidence_event_ids: string[] }[];
  explanation: string;
}

export interface ReviewProvenance {
  requester_id: string;
  provider: string;
  fallback_reason?: string | null;
  model: string;
  snapshot_at: string;
  selected_events: number;
  total_events: number;
  prediction_model_version: string | null;
}

export interface ReviewHistory {
  reviews: { review_id: string; created_at: string; provenance: ReviewProvenance | null }[];
  staff_decisions: { decision_id: string; created_at: string; author_id: string;
    previous_status?: string; review_status: string; notes?: string; assessment_id?: string }[];
}

export interface LLMReviewResult {
  review_id?: string;
  provenance?: ReviewProvenance | null;
  session_id: string;
  student_id?: string;
  exam_question?: string;
  assessment: string;
  observations?: string[];
  relevant_events?: Array<{ timestamp: string; event: string; event_id?: string; significance?: string; detail?: string }>;
  potential_concerns?: string[];
  alternative_explanations: string[] | string;
  limitations?: string[] | string;
  uncertainty?: string;
  recommended_action: string;
  confidence: number | null;
  evidence_summary?: Record<string, any>;
  evidence: Record<string, any>;
}

export interface StaffUser {
  staff_id: string;
  username: string;
  name: string;
  email: string;
  role: string;
  department?: string | null;
  is_active: boolean;
  is_online: boolean;
  last_login?: string;
  last_seen?: string;
  last_seen_relative?: string;
  current_session_name?: string;
}

export interface AdminDashboardData {
  total_staff: number;
  active_staff: number;
  inactive_staff: number;
  currently_logged_in_staff: number;
  active_exam_sessions: number;
  total_students: number;
  staff_members: StaffUser[];
  recent_activity: Array<{
    log_id: string;
    timestamp: string | null;
    action: string;
    actor_name: string;
    details: Record<string, unknown> | string;
  }>;
}

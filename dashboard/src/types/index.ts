export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH';
export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'REVIEW';
export type ExamSessionStatus = 'UPCOMING' | 'ACTIVE' | 'ENDED' | 'CANCELLED';
export type StudentMonitoringStatus = 'NOT_JOINED' | 'LOGGED_IN' | 'MONITORING' | 'DISCONNECTED' | 'SESSION_ENDED';
export type ReviewStatus = 'UNREVIEWED' | 'UNDER_REVIEW' | 'REVIEWED' | 'CLEARED' | 'FLAGGED_FOR_FURTHER_REVIEW';

export interface Indicator {
  type: string;
  severity: SeverityLevel;
  description: string;
}

export interface ExamSession {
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
  exam_question?: string;
}

export interface StudentExamSession {
  student_id: string;
  roll_number: string;
  name: string;
  monitoring_session_id: string;
  login_time?: string;
  monitoring_status: StudentMonitoringStatus;
  last_heartbeat?: string;
  events_count: number;
  risk_score: number;
  risk_level: RiskLevel;
  ml_predicted_label: string;
  review_status: ReviewStatus;
  review_notes?: string;
}

export interface CreateExamSessionPayload {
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

export interface LLMReviewResult {
  session_id: string;
  student_id?: string;
  exam_question?: string;
  assessment: string;
  observations?: string[];
  relevant_events?: Array<{ timestamp: string; event: string; detail?: string }>;
  potential_concerns?: string[];
  alternative_explanations: string;
  limitations?: string;
  uncertainty?: string;
  recommended_action: string;
  confidence: number;
  evidence_summary?: Record<string, any>;
  evidence: Record<string, any>;
}

export interface StaffUser {
  staff_id: string;
  username: string;
  name: string;
  email: string;
  role: string;
  department?: string;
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
    id: string;
    timestamp: string;
    action: string;
    actor: string;
    details: string;
  }>;
}

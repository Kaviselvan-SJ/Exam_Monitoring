from enum import Enum
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class SessionStatus(str, Enum):
    UPCOMING = "UPCOMING"
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"
    CANCELLED = "CANCELLED"
    COMPLETED = "ENDED"
    ABORTED = "CANCELLED"


class StudentMonitoringStatus(str, Enum):
    NOT_JOINED = "NOT_JOINED"
    LOGGED_IN = "LOGGED_IN"
    MONITORING = "MONITORING"
    DISCONNECTED = "DISCONNECTED"
    SESSION_ENDED = "SESSION_ENDED"


class FacultyReviewStatus(str, Enum):
    UNREVIEWED = "UNREVIEWED"
    UNDER_REVIEW = "UNDER_REVIEW"
    REVIEWED = "REVIEWED"
    CLEARED = "CLEARED"
    FLAGGED_FOR_FURTHER_REVIEW = "FLAGGED_FOR_FURTHER_REVIEW"


class FacultyUserDomain(BaseModel):
    staff_id: str
    name: str
    email: str
    role: str = "STAFF"


class ExamSession(BaseModel):
    """Domain model representing a faculty-created examination session."""
    session_id: str
    session_code: str
    session_name: str
    exam_type: str = "Programming Lab"
    description: Optional[str] = None
    start_time: str
    end_time: str
    timezone: str = "Asia/Kolkata"
    status: SessionStatus = SessionStatus.UPCOMING
    created_by_faculty_id: str
    created_at: str
    actual_end_time: Optional[str] = None
    ended_by: Optional[str] = None
    end_reason: Optional[str] = None


class StudentExamSessionDomain(BaseModel):
    id: str
    exam_session_id: str
    student_id: str
    roll_number: str
    student_name: str
    monitoring_session_id: str
    login_time: str
    monitoring_status: StudentMonitoringStatus = StudentMonitoringStatus.LOGGED_IN
    last_heartbeat: Optional[str] = None
    events_count: int = 0
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    ml_predicted_label: Optional[str] = None
    review_status: FacultyReviewStatus = FacultyReviewStatus.UNREVIEWED
    review_notes: Optional[str] = None

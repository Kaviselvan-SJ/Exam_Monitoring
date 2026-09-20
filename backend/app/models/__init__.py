import pkgutil
__path__ = pkgutil.extend_path(__path__, __name__)

from .domain import ExamSession, SessionStatus, StudentMonitoringStatus, FacultyReviewStatus
from .db_models import (
    Base,
    StaffUser,
    Student,
    ExamSessionDB,
    StudentExamSessionDB,
    EventDB,
    PredictionDB,
    LLMReviewDB,
    AuditLogDB,
)

# Backward compatibility aliases
SessionDB = ExamSessionDB
Exam = ExamSessionDB

__all__ = [
    "ExamSession",
    "SessionStatus",
    "StudentMonitoringStatus",
    "FacultyReviewStatus",
    "Base",
    "StaffUser",
    "Student",
    "Exam",
    "ExamSessionDB",
    "StudentExamSessionDB",
    "SessionDB",
    "EventDB",
    "PredictionDB",
    "LLMReviewDB",
    "AuditLogDB",
]

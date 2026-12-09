from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import (
    Column,
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import JSON


class Base(DeclarativeBase):
    """Base class for SQLAlchemy 2.x models."""
    pass


# Helper to use JSONB on Postgres and standard JSON on SQLite
JSONType = JSONB().with_variant(JSON(), "sqlite")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


LEGACY_INSTITUTION = "legacy"


class Institution(Base):
    __tablename__ = "institutions"

    institution_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    notification_sequence: Mapped[int] = mapped_column(BigInteger, server_default="0", nullable=False)


class Lab(Base):
    __tablename__ = "labs"
    __table_args__ = (UniqueConstraint("institution_id", "name", name="uq_lab_institution_name"),)

    lab_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    institution_id: Mapped[str] = mapped_column(ForeignKey("institutions.institution_id"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class LabAssignment(Base):
    __tablename__ = "lab_assignments"

    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.lab_id", ondelete="CASCADE"), primary_key=True)
    staff_id: Mapped[str] = mapped_column(ForeignKey("staff_users.staff_id", ondelete="CASCADE"),
                                          primary_key=True, index=True)


class StaffUser(Base):
    __tablename__ = "staff_users"

    staff_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    institution_id: Mapped[str] = mapped_column(
        ForeignKey("institutions.institution_id"), server_default=LEGACY_INSTITUTION, index=True,
    )
    username: Mapped[Optional[str]] = mapped_column(String(64), unique=True, nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="STAFF", nullable=False)  # ADMIN or STAFF
    department: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    current_session_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_online: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    created_sessions: Mapped[List["ExamSessionDB"]] = relationship("ExamSessionDB", back_populates="creator_faculty")


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (UniqueConstraint("institution_id", "roll_number", name="uq_student_institution_roll"),)

    student_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    institution_id: Mapped[str] = mapped_column(
        ForeignKey("institutions.institution_id"), server_default=LEGACY_INSTITUTION, index=True,
    )
    roll_number: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    hashed_password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exam_participations: Mapped[List["StudentExamSessionDB"]] = relationship("StudentExamSessionDB", back_populates="student", cascade="all, delete-orphan")


class ExamSessionDB(Base):
    __tablename__ = "exam_sessions"
    __table_args__ = (
        Index("ix_exam_sessions_institution_start", "institution_id", "start_time", "session_id"),
        Index("ix_exam_sessions_lab_start", "lab_id", "start_time", "session_id"),
    )

    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    institution_id: Mapped[str] = mapped_column(
        ForeignKey("institutions.institution_id"), server_default=LEGACY_INSTITUTION, index=True,
    )
    lab_id: Mapped[Optional[str]] = mapped_column(ForeignKey("labs.lab_id"), index=True)
    lab: Mapped[Optional[Lab]] = relationship()
    session_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    session_name: Mapped[str] = mapped_column(String(255), nullable=False)
    exam_type: Mapped[str] = mapped_column(String(64), default="Programming Lab", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    exam_question: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="UPCOMING", nullable=False, index=True)
    created_by_faculty_id: Mapped[str] = mapped_column(String(64), ForeignKey("staff_users.staff_id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    actual_end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    end_reason: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    blocked_applications: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    blocked_websites: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    enforcement_mode: Mapped[str] = mapped_column(String(32), default="ALERT_AND_BLOCK", nullable=False)
    notify_on_blocked_app: Mapped[bool] = mapped_column(default=True, nullable=False)
    notify_on_blocked_website: Mapped[bool] = mapped_column(default=True, nullable=False)
    notify_on_exam_ended: Mapped[bool] = mapped_column(default=True, nullable=False)
    capture_clipboard_text: Mapped[bool] = mapped_column(default=False, nullable=False)


    creator_faculty: Mapped["StaffUser"] = relationship("StaffUser", back_populates="created_sessions")
    participations: Mapped[List["StudentExamSessionDB"]] = relationship("StudentExamSessionDB", back_populates="exam_session", cascade="all, delete-orphan")
    events: Mapped[List["EventDB"]] = relationship("EventDB", back_populates="exam_session", cascade="all, delete-orphan")
    predictions: Mapped[List["PredictionDB"]] = relationship("PredictionDB", back_populates="exam_session", cascade="all, delete-orphan")
    llm_reviews: Mapped[List["LLMReviewDB"]] = relationship("LLMReviewDB", back_populates="exam_session", cascade="all, delete-orphan")


class StudentExamSessionDB(Base):
    __tablename__ = "student_exam_sessions"
    __table_args__ = (UniqueConstraint("exam_session_id", "student_id", name="uq_exam_participation"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_session_id: Mapped[str] = mapped_column(String(64), ForeignKey("exam_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[str] = mapped_column(String(64), ForeignKey("students.student_id", ondelete="CASCADE"), nullable=False, index=True)
    monitoring_session_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    login_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    monitoring_status: Mapped[str] = mapped_column(String(32), default="LOGGED_IN", nullable=False)
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    browser_last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    capture_health: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    events_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    ml_predicted_label: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="UNREVIEWED", nullable=False)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    exam_session: Mapped["ExamSessionDB"] = relationship("ExamSessionDB", back_populates="participations")
    student: Mapped["Student"] = relationship("Student", back_populates="exam_participations")


class EventDB(Base):
    __tablename__ = "events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_session_id: Mapped[str] = mapped_column(String(64), ForeignKey("exam_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[str] = mapped_column(String(64), ForeignKey("students.student_id", ondelete="CASCADE"), nullable=False, index=True)
    monitoring_session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    data: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exam_session: Mapped["ExamSessionDB"] = relationship("ExamSessionDB", back_populates="events")

    __table_args__ = (
        Index("ix_events_session_student_ts", "exam_session_id", "student_id", "timestamp"),
    )


class PredictionDB(Base):
    __tablename__ = "predictions"

    prediction_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_session_id: Mapped[str] = mapped_column(String(64), ForeignKey("exam_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[str] = mapped_column(String(64), ForeignKey("students.student_id", ondelete="CASCADE"), nullable=False, index=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    features: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    explanation: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exam_session: Mapped["ExamSessionDB"] = relationship("ExamSessionDB", back_populates="predictions")


class LLMReviewDB(Base):
    __tablename__ = "llm_reviews"

    review_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_session_id: Mapped[str] = mapped_column(String(64), ForeignKey("exam_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[str] = mapped_column(String(64), ForeignKey("students.student_id", ondelete="CASCADE"), nullable=False, index=True)
    assessment: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    alternative_explanations: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    uncertainty: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    exam_session: Mapped["ExamSessionDB"] = relationship("ExamSessionDB", back_populates="llm_reviews")


class AuditLogDB(Base):
    __tablename__ = "audit_logs"

    log_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)  # FACULTY, STUDENT, SYSTEM
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    exam_session_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    student_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)



class ExamNotification(Base):
    __tablename__ = "exam_notifications"
    __table_args__ = (
        Index("ix_exam_notifications_scope_sequence", "exam_session_id", "sequence"),
        Index("ix_exam_notifications_created", "created_at"),
    )

    institution_id: Mapped[str] = mapped_column(ForeignKey("institutions.institution_id"), primary_key=True)
    sequence: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    exam_session_id: Mapped[str] = mapped_column(ForeignKey("exam_sessions.session_id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    payload: Mapped[Dict[str, Any]] = mapped_column(JSONType)

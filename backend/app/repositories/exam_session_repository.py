import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete

from models.db_models import (
    ExamSessionDB,
    StudentExamSessionDB,
    Student,
    StaffUser,
    EventDB,
    PredictionDB,
    LLMReviewDB,
    AuditLogDB,
)


class ExamSessionRepository:
    """Repository for managing exam sessions, student enrollments, event persistence, and audit logs in SQL database."""

    def __init__(self, db: Session):
        self.db = db

    def create_exam_session(
        self,
        session_code: str,
        session_name: str,
        exam_type: str,
        description: Optional[str],
        start_time: datetime,
        end_time: datetime,
        timezone_str: str,
        faculty_id: str,
        status: str = "UPCOMING",
        exam_question: Optional[str] = None,
        blocked_applications: Optional[List[str]] = None,
        blocked_websites: Optional[List[str]] = None,
        enforcement_mode: str = "ALERT_AND_BLOCK",
        notify_on_blocked_app: bool = True,
        notify_on_blocked_website: bool = True,
        notify_on_exam_ended: bool = True,
    ) -> ExamSessionDB:
        session_id = f"SESS-{uuid.uuid4().hex[:12].upper()}"
        session = ExamSessionDB(
            session_id=session_id,
            session_code=session_code,
            session_name=session_name,
            exam_type=exam_type,
            description=description,
            exam_question=exam_question,
            start_time=start_time,
            end_time=end_time,
            timezone=timezone_str,
            status=status,
            created_by_faculty_id=faculty_id,
            blocked_applications=blocked_applications or [],
            blocked_websites=blocked_websites or [],
            enforcement_mode=enforcement_mode,
            notify_on_blocked_app=notify_on_blocked_app,
            notify_on_blocked_website=notify_on_blocked_website,
            notify_on_exam_ended=notify_on_exam_ended,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session


    def get_by_code_or_id(self, code_or_id: str) -> Optional[ExamSessionDB]:
        stmt = select(ExamSessionDB).where(
            (ExamSessionDB.session_code == code_or_id) | (ExamSessionDB.session_id == code_or_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_exam_sessions(self, status: Optional[str] = None, faculty_id: Optional[str] = None) -> List[ExamSessionDB]:
        stmt = select(ExamSessionDB)
        if status:
            stmt = stmt.where(ExamSessionDB.status == status)
        if faculty_id:
            stmt = stmt.where(ExamSessionDB.created_by_faculty_id == faculty_id)
        stmt = stmt.order_by(ExamSessionDB.start_time.desc())
        return list(self.db.execute(stmt).scalars().all())

    def update_session_status(
        self, session_id: str, status: str, ended_by: Optional[str] = None, end_reason: Optional[str] = None
    ) -> Optional[ExamSessionDB]:
        session = self.get_by_code_or_id(session_id)
        if not session:
            return None
        session.status = status
        if status in ("ENDED", "CANCELLED"):
            session.actual_end_time = datetime.now(timezone.utc)
            if ended_by:
                session.ended_by = ended_by
            if end_reason:
                session.end_reason = end_reason
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_or_create_student(self, roll_number: str, name: str, password: Optional[str] = None) -> Student:
        stmt = select(Student).where(Student.roll_number == roll_number)
        student = self.db.execute(stmt).scalar_one_or_none()
        if not student:
            student_id = f"STU-{roll_number.replace('-', '').upper()}"
            student = Student(
                student_id=student_id,
                roll_number=roll_number,
                name=name,
                hashed_password=password,
            )
            self.db.add(student)
            self.db.commit()
            self.db.refresh(student)
        return student

    def enroll_student_in_session(self, exam_session_id: str, student_id: str) -> StudentExamSessionDB:
        stmt = select(StudentExamSessionDB).where(
            StudentExamSessionDB.exam_session_id == exam_session_id,
            StudentExamSessionDB.student_id == student_id,
        )
        existing = self.db.execute(stmt).scalar_one_or_none()
        if existing:
            existing.monitoring_status = "MONITORING"
            existing.last_heartbeat = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        part_id = f"PART-{uuid.uuid4().hex[:12].upper()}"
        monitoring_session_id = f"MON-{uuid.uuid4().hex[:12].upper()}"
        participation = StudentExamSessionDB(
            id=part_id,
            exam_session_id=exam_session_id,
            student_id=student_id,
            monitoring_session_id=monitoring_session_id,
            login_time=datetime.now(timezone.utc),
            monitoring_status="MONITORING",
            last_heartbeat=datetime.now(timezone.utc),
        )
        self.db.add(participation)
        self.db.commit()
        self.db.refresh(participation)
        return participation

    def update_student_heartbeat(self, exam_session_id: str, student_id: str, status: str = "MONITORING") -> Optional[StudentExamSessionDB]:
        participation = self.get_student_session(exam_session_id, student_id)
        if participation:
            participation.last_heartbeat = datetime.now(timezone.utc)
            participation.monitoring_status = status
            self.db.commit()
            self.db.refresh(participation)
        return participation

    def get_students_for_session(self, exam_session_id: str) -> List[StudentExamSessionDB]:
        stmt = select(StudentExamSessionDB).where(StudentExamSessionDB.exam_session_id == exam_session_id)
        return list(self.db.execute(stmt).scalars().all())

    def get_student_session(self, exam_session_id: str, student_id: str) -> Optional[StudentExamSessionDB]:
        # 1. Direct match
        stmt = select(StudentExamSessionDB).where(
            StudentExamSessionDB.exam_session_id == exam_session_id,
            (StudentExamSessionDB.student_id == student_id) |
            (StudentExamSessionDB.student_id == f"STU-{student_id.replace('-', '').upper()}")
        )
        part = self.db.execute(stmt).scalars().first()
        if part:
            return part

        # 2. Match via Student table (roll_number or student_id)
        student_stmt = select(Student).where(
            (Student.student_id == student_id) | (Student.roll_number == student_id)
        )
        student = self.db.execute(student_stmt).scalar_one_or_none()
        if student:
            stmt = select(StudentExamSessionDB).where(
                StudentExamSessionDB.exam_session_id == exam_session_id,
                StudentExamSessionDB.student_id == student.student_id,
            )
            return self.db.execute(stmt).scalars().first()

        return None


    def log_audit_event(
        self,
        actor_id: str,
        actor_role: str,
        action: str,
        exam_session_id: Optional[str] = None,
        student_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditLogDB:
        log_id = f"AUD-{uuid.uuid4().hex[:12].upper()}"
        log_entry = AuditLogDB(
            log_id=log_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            exam_session_id=exam_session_id,
            student_id=student_id,
            details=details or {},
        )
        self.db.add(log_entry)
        self.db.commit()
        return log_entry

    def delete_exam_session(self, exam_session_id: str) -> bool:
        session = self.get_by_code_or_id(exam_session_id)
        if not session:
            return False

        self.db.execute(delete(EventDB).where(EventDB.exam_session_id == session.session_id))
        self.db.execute(delete(StudentExamSessionDB).where(StudentExamSessionDB.exam_session_id == session.session_id))
        self.db.execute(delete(AuditLogDB).where(AuditLogDB.exam_session_id == session.session_id))
        self.db.delete(session)
        self.db.commit()
        return True

    def save_llm_review(
        self,
        exam_session_id: str,
        student_id: str,
        assessment: str,
        evidence: Dict[str, Any],
        alternative_explanations: str,
        confidence: float,
        uncertainty: str,
        recommended_action: str,
    ) -> LLMReviewDB:
        stmt = select(LLMReviewDB).where(
            LLMReviewDB.exam_session_id == exam_session_id,
            LLMReviewDB.student_id == student_id,
        )
        existing = self.db.execute(stmt).scalars().first()
        if existing:
            existing.assessment = assessment
            existing.evidence = evidence
            existing.alternative_explanations = alternative_explanations
            existing.confidence = confidence
            existing.uncertainty = uncertainty
            existing.recommended_action = recommended_action
            existing.created_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        review_id = f"REV-{uuid.uuid4().hex[:12].upper()}"
        review = LLMReviewDB(
            review_id=review_id,
            exam_session_id=exam_session_id,
            student_id=student_id,
            assessment=assessment,
            evidence=evidence,
            alternative_explanations=alternative_explanations,
            confidence=confidence,
            uncertainty=uncertainty,
            recommended_action=recommended_action,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(review)
        self.db.commit()
        self.db.refresh(review)
        return review

    def get_llm_review(self, exam_session_id: str, student_id: str) -> Optional[LLMReviewDB]:
        stmt = select(LLMReviewDB).where(
            LLMReviewDB.exam_session_id == exam_session_id,
            LLMReviewDB.student_id == student_id,
        ).order_by(LLMReviewDB.created_at.desc())
        return self.db.execute(stmt).scalars().first()


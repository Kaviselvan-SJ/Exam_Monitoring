import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select

from models.db_models import Student, ExamSessionDB, EventDB
SessionDB = ExamSessionDB

logger = logging.getLogger(__name__)


class SessionRepository:
    """Database repository for Students, Exams, Sessions, and Events."""

    def __init__(self, db: Session):
        self.db = db

    def get_or_create_student(self, student_id: str, name: Optional[str] = None) -> Student:
        """Fetch existing Student record or create new baseline Student."""
        student = self.db.get(Student, student_id)
        if not student:
            student = Student(student_id=student_id, name=name or f"Student {student_id}")
            self.db.add(student)
            self.db.flush()
        return student

    def get_or_create_exam(self, exam_id: str, title: Optional[str] = None) -> ExamSessionDB:
        """Fetch existing ExamSession record or create new baseline ExamSession."""
        exam = self.db.get(ExamSessionDB, exam_id)
        if not exam:
            from datetime import datetime, timezone, timedelta
            now = datetime.now(timezone.utc)
            exam = ExamSessionDB(
                session_id=exam_id,
                session_code=exam_id,
                session_name=title or f"Exam {exam_id}",
                created_by_faculty_id="FACULTY-001",
                start_time=now,
                end_time=now + timedelta(hours=2),
                status="ACTIVE",
            )
            self.db.add(exam)
            self.db.flush()
        return exam

    def create_session(
        self,
        session_id: str,
        student_id: str,
        exam_id: str,
        start_time: datetime,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> SessionDB:
        """Create a new exam session record in PostgreSQL."""
        try:
            self.get_or_create_student(student_id)
            self.get_or_create_exam(exam_id)

            session = SessionDB(
                session_id=session_id,
                student_id=student_id,
                exam_id=exam_id,
                status="ACTIVE",
                start_time=start_time,
                session_metadata=metadata or {},
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            return session
        except Exception as e:
            self.db.rollback()
            logger.error("Failed to create session in database: %s", e)
            raise

    def get_session(self, session_id: str) -> Optional[SessionDB]:
        """Fetch a session record by session_id."""
        return self.db.get(SessionDB, session_id)

    def end_session(self, session_id: str, end_time: datetime, reason: Optional[str] = None) -> Optional[SessionDB]:
        """Update session status to COMPLETED and save end_time."""
        session = self.get_session(session_id)
        if not session:
            return None
        try:
            session.status = "COMPLETED"
            session.end_time = end_time
            if reason:
                meta = dict(session.session_metadata or {})
                meta["end_reason"] = reason
                session.session_metadata = meta

            self.db.commit()
            self.db.refresh(session)
            return session
        except Exception as e:
            self.db.rollback()
            logger.error("Failed to end session %s in database: %s", session_id, e)
            raise

    def save_event(
        self,
        event_id: str,
        session_id: str,
        timestamp: datetime,
        event_type: str,
        source: str,
        data: Dict[str, Any],
    ) -> bool:
        """Save a telemetry event to database. Handles duplicate event IDs gracefully."""
        # 1. Deduplication check before insertion
        existing = self.db.get(EventDB, event_id)
        if existing:
            logger.warning("Duplicate event_id '%s' ignored in database.", event_id)
            return False

        session = self.get_session(session_id)
        if not session:
            logger.error("Cannot save event '%s': Session '%s' not found.", event_id, session_id)
            return False

        try:
            event = EventDB(
                event_id=event_id,
                session_id=session_id,
                timestamp=timestamp,
                event_type=event_type,
                source=source,
                data=data,
            )
            self.db.add(event)
            session.event_count += 1
            self.db.commit()
            return True
        except IntegrityError as ie:
            self.db.rollback()
            logger.warning("IntegrityError inserting event_id '%s': %s", event_id, ie)
            return False
        except Exception as e:
            self.db.rollback()
            logger.error("Failed to insert event '%s': %s", event_id, e)
            raise

    def get_session_events(self, session_id: str) -> List[EventDB]:
        """Fetch all events for a given session sorted by timestamp."""
        stmt = select(EventDB).where(EventDB.session_id == session_id).order_by(EventDB.timestamp.asc())
        return list(self.db.scalars(stmt).all())

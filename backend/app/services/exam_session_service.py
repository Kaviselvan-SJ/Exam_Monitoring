import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
import pytz
from sqlalchemy.orm import Session

from models.db_models import ExamSessionDB, StudentExamSessionDB
from repositories.exam_session_repository import ExamSessionRepository

logger = logging.getLogger(__name__)

IST = pytz.timezone("Asia/Kolkata")


class ExamSessionService:
    """Service handling business rules, IST time parsing, dynamic session status calculation, and student join validation."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = ExamSessionRepository(db)

    @staticmethod
    def parse_ist_to_utc(date_str: str, time_str: str) -> datetime:
        """Parse IST date (YYYY-MM-DD or DD/MM/YYYY or DD-MM-YYYY) and time (HH:MM or HH:MM AM/PM) to UTC datetime."""
        clean_date = date_str.replace('/', '-').strip()
        parts = clean_date.split('-')
        if len(parts[0]) == 4:
            # YYYY-MM-DD
            formatted_date_str = clean_date
        else:
            # DD-MM-YYYY
            formatted_date_str = f"{parts[2]}-{parts[1]:0>2}-{parts[0]:0>2}"

        datetime_str = f"{formatted_date_str} {time_str.strip()}"
        try:
            if "AM" in time_str.upper() or "PM" in time_str.upper():
                naive_dt = datetime.strptime(datetime_str, "%Y-%m-%d %I:%M %p")
            else:
                naive_dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
        except ValueError:
            # Try alternate format
            naive_dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")

        ist_dt = IST.localize(naive_dt)
        return ist_dt.astimezone(pytz.utc)

    def calculate_session_status(self, session: ExamSessionDB) -> str:
        """Determine authoritative session status based on current UTC server time."""
        if session.status in ("ENDED", "CANCELLED"):
            return session.status

        now_utc = datetime.now(timezone.utc)

        # Make start_time & end_time timezone-aware UTC if needed
        start_utc = session.start_time if session.start_time.tzinfo else session.start_time.replace(tzinfo=timezone.utc)
        end_utc = session.end_time if session.end_time.tzinfo else session.end_time.replace(tzinfo=timezone.utc)

        if now_utc < start_utc:
            return "UPCOMING"
        elif start_utc <= now_utc < end_utc:
            return "ACTIVE"
        else:
            # Auto-expire session if end_time reached
            if session.status != "ENDED":
                self.repo.update_session_status(session.session_id, "ENDED", ended_by="SYSTEM", end_reason="SCHEDULED_END")
            return "ENDED"

    def create_session(
        self,
        session_name: str,
        session_code: str,
        exam_type: str,
        description: Optional[str],
        start_date: str,
        start_time: str,
        end_date: str,
        end_time: str,
        faculty_id: str,
        timezone_name: str = "Asia/Kolkata",
        exam_question: Optional[str] = None,
        blocked_applications: Optional[List[str]] = None,
        blocked_websites: Optional[List[str]] = None,
        enforcement_mode: str = "ALERT_AND_BLOCK",
        notify_on_blocked_app: bool = True,
        notify_on_blocked_website: bool = True,
        notify_on_exam_ended: bool = True,
    ) -> Dict[str, Any]:

        if not session_name or not session_name.strip():
            raise ValueError("Session name cannot be empty")
        if not session_code or not session_code.strip():
            raise ValueError("Session code cannot be empty")

        clean_code = session_code.strip().replace(" ", "_")
        existing = self.repo.get_by_code_or_id(clean_code)
        if existing:
            raise ValueError(f"Session code '{clean_code}' already exists.")

        start_utc = self.parse_ist_to_utc(start_date, start_time)
        end_utc = self.parse_ist_to_utc(end_date, end_time)

        if end_utc <= start_utc:
            raise ValueError("Examination end time must be after start time.")

        now_utc = datetime.now(timezone.utc)
        if now_utc < start_utc:
            initial_status = "UPCOMING"
        elif start_utc <= now_utc < end_utc:
            initial_status = "ACTIVE"
        else:
            initial_status = "ENDED"

        session = self.repo.create_exam_session(
            session_code=clean_code,
            session_name=session_name.strip(),
            exam_type=exam_type,
            description=description,
            exam_question=exam_question,
            start_time=start_utc,
            end_time=end_utc,
            timezone_str=timezone_name,
            faculty_id=faculty_id,
            status=initial_status,
            blocked_applications=blocked_applications or [],
            blocked_websites=blocked_websites or [],
            enforcement_mode=enforcement_mode,
            notify_on_blocked_app=notify_on_blocked_app,
            notify_on_blocked_website=notify_on_blocked_website,
            notify_on_exam_ended=notify_on_exam_ended,
        )

        self.repo.log_audit_event(
            actor_id=faculty_id,
            actor_role="FACULTY",
            action="SESSION_CREATED",
            exam_session_id=session.session_id,
            details={"session_code": clean_code, "session_name": session_name},
        )

        return self.format_session_dict(session)

    def validate_student_join(self, session_code_or_id: str, roll_number: str, name: str, password: Optional[str]) -> Dict[str, Any]:
        """Validate student credentials and verify session is active according to backend server time."""
        session = self.repo.get_by_code_or_id(session_code_or_id)
        if not session:
            raise ValueError(f"Examination Session '{session_code_or_id}' does not exist.")

        current_status = self.calculate_session_status(session)
        if current_status == "UPCOMING":
            start_ist = session.start_time.astimezone(IST).strftime("%d-%b-%Y %I:%M %p IST")
            raise ValueError(f"Examination session has not started yet. Scheduled to start at {start_ist}.")
        elif current_status in ("ENDED", "CANCELLED"):
            raise ValueError("Examination session has concluded. Further student logins are closed.")

        student = self.repo.get_or_create_student(roll_number, name, password)
        participation = self.repo.enroll_student_in_session(session.session_id, student.student_id)

        self.repo.log_audit_event(
            actor_id=student.student_id,
            actor_role="STUDENT",
            action="STUDENT_JOINED",
            exam_session_id=session.session_id,
            student_id=student.student_id,
            details={"roll_number": roll_number, "monitoring_session_id": participation.monitoring_session_id},
        )

        return {
            "status": "success",
            "session_id": session.session_id,
            "session_code": session.session_code,
            "session_name": session.session_name,
            "student_id": student.student_id,
            "roll_number": student.roll_number,
            "student_name": student.name,
            "monitoring_session_id": participation.monitoring_session_id,
            "token": f"stu-token-{student.student_id}",
            "exam_start_time_iso": session.start_time.isoformat(),
            "exam_end_time_iso": session.end_time.isoformat(),
            "exam_end_time_ist": session.end_time.astimezone(IST).strftime("%I:%M %p IST"),
            "blocked_applications": session.blocked_applications or [],
            "blocked_websites": session.blocked_websites or [],
            "enforcement_mode": session.enforcement_mode or "ALERT_AND_BLOCK",
        }

    def format_session_dict(self, session: ExamSessionDB) -> Dict[str, Any]:
        current_status = self.calculate_session_status(session)
        start_ist = session.start_time.astimezone(IST)
        end_ist = session.end_time.astimezone(IST)

        students = self.repo.get_students_for_session(session.session_id)
        total_students = len(students)
        now_utc = datetime.now(timezone.utc)
        active_students = 0
        requires_review = 0
        high_risk_signals = 0

        for s in students:
            # Active if last heartbeat was within last 45 seconds
            if s.last_heartbeat:
                hb_utc = s.last_heartbeat if s.last_heartbeat.tzinfo else s.last_heartbeat.replace(tzinfo=timezone.utc)
                if (now_utc - hb_utc).total_seconds() < 45 and current_status == "ACTIVE":
                    active_students += 1

            if s.review_status in ("UNDER_REVIEW", "FLAGGED_FOR_FURTHER_REVIEW") or (s.risk_score and s.risk_score > 0.5):
                requires_review += 1
            if s.risk_score and s.risk_score >= 0.7:
                high_risk_signals += 1

        return {
            "session_id": session.session_id,
            "session_code": session.session_code,
            "session_name": session.session_name,
            "exam_type": session.exam_type,
            "description": session.description,
            "exam_question": session.exam_question,
            "start_time_iso": session.start_time.isoformat(),
            "end_time_iso": session.end_time.isoformat(),
            "start_time_ist": start_ist.strftime("%d-%b-%Y %I:%M %p IST"),
            "end_time_ist": end_ist.strftime("%d-%b-%Y %I:%M %p IST"),
            "start_date": start_ist.strftime("%Y-%m-%d"),
            "start_time": start_ist.strftime("%I:%M %p"),
            "end_date": end_ist.strftime("%Y-%m-%d"),
            "end_time": end_ist.strftime("%I:%M %p"),
            "timezone": session.timezone,
            "status": current_status,
            "created_by_faculty_id": session.created_by_faculty_id,
            "total_students": total_students,
            "active_students": active_students,
            "requires_review": requires_review,
            "high_risk_signals": high_risk_signals,
            "actual_end_time": session.actual_end_time.isoformat() if session.actual_end_time else None,
            "ended_by": session.ended_by,
            "end_reason": session.end_reason,
            "blocked_applications": session.blocked_applications or [],
            "blocked_websites": session.blocked_websites or [],
            "enforcement_mode": session.enforcement_mode or "ALERT_AND_BLOCK",
            "notify_on_blocked_app": session.notify_on_blocked_app,
            "notify_on_blocked_website": session.notify_on_blocked_website,
            "notify_on_exam_ended": session.notify_on_exam_ended,
        }

    def delete_session(self, session_code_or_id: str) -> bool:
        """Permanently delete examination session record and associated logs."""
        session = self.repo.get_by_code_or_id(session_code_or_id)
        if not session:
            return False
        return self.repo.delete_exam_session(session.session_id)



import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db.session import get_db
import asyncio
from models.db_models import EventDB, StudentExamSessionDB, Student
from schemas.event import EventIngestRequest, EventIngestResponse, EventListResponse
from services.exam_session_service import ExamSessionService
from utils.security import verify_api_key
from routers.websocket import notifier_manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Events"])


class HeartbeatPingRequest(BaseModel):
    exam_session_id: str
    student_id: str
    monitoring_session_id: Optional[str] = None
    status: str = "MONITORING"


class HeartbeatPingResponse(BaseModel):
    status: str
    session_status: str
    message: str


@router.post(
    "/events",
    response_model=EventIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Standardized Telemetry Event",
)
async def ingest_event(
    req: EventIngestRequest,
    db: Session = Depends(get_db),
):
    """Validate and ingest raw telemetry event from monitoring agent or browser extension."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(req.session_id)
    if not session:
        exam_session_id = req.session_id
    else:
        exam_session_id = session.session_id

    now_utc = datetime.now(timezone.utc)
    try:
        dt_ts = datetime.fromisoformat(req.timestamp)
    except Exception:
        dt_ts = now_utc

    event_type_str = req.event_type.value if hasattr(req.event_type, 'value') else str(req.event_type)

    # Resolve student object by student_id OR roll_number
    student_obj = db.query(Student).filter(
        (Student.student_id == req.student_id) | (Student.roll_number == req.student_id)
    ).first()

    if not student_obj:
        student_obj = service.repo.get_or_create_student(req.student_id, f"Candidate {req.student_id}")

    actual_student_id = student_obj.student_id

    # Auto-enroll student in session if not enrolled yet
    part = service.repo.get_student_session(exam_session_id, actual_student_id)
    if not part and session:
        part = service.repo.enroll_student_in_session(session.session_id, actual_student_id)

    evt = EventDB(
        event_id=req.event_id,
        exam_session_id=exam_session_id,
        student_id=actual_student_id,
        monitoring_session_id=req.session_id,
        timestamp=dt_ts,
        event_type=event_type_str,
        source=req.source,
        data=req.data or {},
    )
    db.add(evt)

    if part:
        part.events_count += 1
        part.last_heartbeat = now_utc

    db.commit()


    # Trigger real-time WebSocket alert notification
    roll_no = student_obj.roll_number if student_obj else req.student_id
    student_name = student_obj.name if student_obj else "Student"

    data_obj = req.data or {}
    is_blocked_app = event_type_str in ("BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED") or data_obj.get("is_blocked") is True
    is_blocked_site = event_type_str in ("BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED")
    is_ai_tool = event_type_str == "AI_TOOL_INTERACTION" or data_obj.get("is_ai_tool") is True

    severity = "INFORMATIONAL"
    if is_blocked_app or is_blocked_site:
        severity = "CRITICAL"
    elif is_ai_tool:
        severity = "HIGH"
    elif event_type_str == "PROCESS_STARTED" and any(app in str(data_obj).lower() for app in ["notepad", "cmd", "powershell", "calc"]):
        severity = "HIGH"
    elif event_type_str in ("EXAM_ENDED", "STUDENT_SUBMITTED", "CLIPBOARD_PASTE", "SEARCH"):
        severity = "MEDIUM"

    # Dynamically update candidate risk score on violation events
    if part:
        if is_blocked_app or is_blocked_site:
            part.risk_score = min(1.0, (part.risk_score or 0.0) + 0.40)
            part.risk_level = "HIGH"
        elif is_ai_tool:
            part.risk_score = min(1.0, (part.risk_score or 0.0) + 0.25)
            part.risk_level = "MEDIUM" if (part.risk_score or 0.0) < 0.7 else "HIGH"
        elif severity == "HIGH":
            part.risk_score = min(1.0, (part.risk_score or 0.0) + 0.15)
        db.commit()

    ws_payload = {
        "event_type": event_type_str,
        "session_id": exam_session_id,
        "student_id": req.student_id,
        "roll_number": roll_no,
        "student_name": student_name,
        "timestamp": dt_ts.isoformat(),
        "source": req.source,
        "severity": severity,
        "data": data_obj,
    }

    try:
        await notifier_manager.broadcast_event(ws_payload, exam_session_id)
    except Exception as e:
        logger.warning(f"Could not broadcast WS event: {e}")

    return EventIngestResponse(

        status="success",
        event_id=req.event_id,
        processed_at=now_utc.isoformat(),
    )



@router.post("/events/heartbeat", response_model=HeartbeatPingResponse)
def ping_heartbeat(req: HeartbeatPingRequest, db: Session = Depends(get_db)):
    """Student agent sends periodic heartbeat. Returns current session status (ACTIVE or ENDED)."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(req.exam_session_id)
    if not session:
        return HeartbeatPingResponse(status="error", session_status="ENDED", message="Session not found.")

    current_status = service.calculate_session_status(session)
    service.repo.update_student_heartbeat(session.session_id, req.student_id, status="MONITORING" if current_status == "ACTIVE" else "SESSION_ENDED")

    if current_status == "ENDED":
        return HeartbeatPingResponse(
            status="success",
            session_status="ENDED",
            message="Examination session has concluded. Monitoring must terminate.",
        )
    return HeartbeatPingResponse(
        status="success",
        session_status="ACTIVE",
        message="Monitoring session is active.",
    )

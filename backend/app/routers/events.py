import logging
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from db.session import get_db
from models.db_models import EventDB, ExamSessionDB, StudentExamSessionDB
from schemas.event import EventIngestRequest, EventIngestResponse
from services.exam_session_service import ExamSessionService, as_utc, capture_upload_token
from services.analysis_service import default_analysis_service, observed_ai_navigation
from services.activity import LIVE_TYPES, update_live_score
from utils.security import require_capture_upload, require_participation
from utils.evidence import evidence_metadata
from services.notifications import enqueue_notification

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Events"])


class HeartbeatPingRequest(BaseModel):
    exam_session_id: str
    student_id: str
    monitoring_session_id: Optional[str] = None
    source: Literal["desktop", "browser"] = "desktop"
    ready_sensors: list[Literal["process_monitor", "window_monitor", "clipboard_monitor", "file_monitor"]] = Field(
        default_factory=list, max_length=4
    )
    lost_events: int = Field(default=0, ge=0, le=2147483647)
    pending_events: Optional[int] = Field(default=None, ge=0, le=2147483647)
    rejected_events: Optional[int] = Field(default=None, ge=0, le=2147483647)


class HeartbeatPingResponse(BaseModel):
    status: str
    session_status: str
    message: str


def lock_exam_and_participation(db: Session, part: StudentExamSessionDB):
    exam = db.scalar(select(ExamSessionDB).where(ExamSessionDB.session_id == part.exam_session_id)
                     .with_for_update(read=True).execution_options(populate_existing=True))
    locked = db.scalar(select(StudentExamSessionDB).where(StudentExamSessionDB.id == part.id)
                       .with_for_update().execution_options(populate_existing=True))
    if exam is None or locked is None:
        raise HTTPException(status_code=409, detail="Participation was removed")
    return exam, locked


@router.post(
    "/events",
    response_model=EventIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest Standardized Telemetry Event",
)
def ingest_event(
    req: EventIngestRequest,
    db: Session = Depends(get_db),
    part: StudentExamSessionDB = Depends(require_participation),
):
    """Ingest telemetry for the authenticated participation."""
    return record_event(req, db, part)


@router.post("/events/capture", response_model=EventIngestResponse, status_code=201)
def upload_captured_event(req: EventIngestRequest, db: Session = Depends(get_db),
                          upload=Depends(require_capture_upload)):
    part, source = upload
    browser_types = {"BLOCKED_WEBSITE_ACCESS", "DOMAIN_VISIT", "SEARCH", "AI_TOOL_INTERACTION"}
    desktop_sources = {"process_monitor", "window_monitor", "clipboard_monitor", "file_monitor", "student_client_gui"}
    if source == "browser":
        allowed = req.source == "browser_extension" and req.event_type.value in browser_types
    else:
        allowed = (req.source in desktop_sources and req.event_type.value not in browser_types
                   and (req.event_type.value == "STUDENT_SUBMITTED") == (req.source == "student_client_gui"))
    if not allowed:
        raise HTTPException(status_code=403, detail="Event does not match capture credential")
    return record_event(req, db, part, capture_upload=True)


def record_event(req, db, part, *, capture_upload=False):
    session, part = lock_exam_and_participation(db, part)
    exam_session_id = session.session_id
    student_obj = part.student
    actual_student_id = part.student_id
    if req.session_id not in (session.session_id, session.session_code) or req.student_id not in (
        actual_student_id, student_obj.roll_number
    ):
        raise HTTPException(status_code=403, detail="Telemetry identity does not match participation")

    now_utc = datetime.now(timezone.utc)
    dt_ts = datetime.fromisoformat(req.timestamp).astimezone(timezone.utc)
    requested_event_type = req.event_type.value
    event_type_str = requested_event_type
    ai_navigation = bool(observed_ai_navigation and observed_ai_navigation(event_type_str, req.source, req.data))
    if event_type_str in ("AI_TOOL_INTERACTION", "AI_DOMAIN_INTERACTION") and not ai_navigation:
        event_type_str = "DOMAIN_VISIT"
    data_obj = evidence_metadata(
        event_type_str, req.data,
        include_clipboard_text=session.capture_clipboard_text and req.source == "clipboard_monitor",
    )
    monitoring_id = part.monitoring_session_id

    def duplicate_response(existing_evt):
        existing_timestamp = existing_evt.timestamp
        if existing_timestamp.tzinfo is None:
            existing_timestamp = existing_timestamp.replace(tzinfo=timezone.utc)
        if (existing_evt.monitoring_session_id != monitoring_id or existing_timestamp != dt_ts
                or existing_evt.event_type not in (event_type_str, requested_event_type)
                or existing_evt.source != req.source or existing_evt.data != data_obj):
            raise HTTPException(status_code=409, detail="Event identifier conflict")
        return EventIngestResponse(
            status="duplicate", event_id=req.event_id,
            processed_at=existing_evt.created_at.isoformat() if existing_evt.created_at else now_utc.isoformat(),
        )

    existing_evt = db.get(EventDB, req.event_id)
    if existing_evt:
        return duplicate_response(existing_evt)

    if capture_upload:
        cutoff = as_utc(session.end_time)
        if session.actual_end_time:
            cutoff = min(cutoff, as_utc(session.actual_end_time))
        if (not part.login_time or dt_ts < max(as_utc(session.start_time), as_utc(part.login_time))
                or dt_ts >= cutoff or dt_ts > now_utc + timedelta(seconds=5)):
            raise HTTPException(status_code=409, detail="Capture timestamp is outside the exam window")
        if part.submitted_at and (event_type_str == "STUDENT_SUBMITTED" or dt_ts > as_utc(part.submitted_at)):
            raise HTTPException(status_code=409, detail="Capture is outside the submitted participation")
    else:
        if ExamSessionService(db).calculate_session_status(session) != "ACTIVE":
            raise HTTPException(status_code=409, detail="Exam is closed to telemetry")
        if part.submitted_at:
            raise HTTPException(status_code=409, detail="Participation has been submitted")
    if event_type_str == "STUDENT_SUBMITTED":
        part.submitted_at = dt_ts if capture_upload else now_utc
        part.monitoring_status = "SUBMITTED"

    evt = EventDB(
        event_id=req.event_id,
        exam_session_id=exam_session_id,
        student_id=actual_student_id,
        monitoring_session_id=part.monitoring_session_id,
        timestamp=dt_ts,
        event_type=event_type_str,
        source=req.source,
        data=data_obj,
    )

    part.events_count += 1

    # Trigger real-time WebSocket alert notification
    roll_no = student_obj.roll_number if student_obj else req.student_id
    student_name = student_obj.name if student_obj else "Student"

    # The follow-up APPLICATION_BLOCKED outcome belongs to the original detection.
    is_blocked_app = event_type_str == "BLOCKED_APPLICATION_DETECTED"
    is_blocked_site = event_type_str in ("BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED")
    is_ai_tool = ai_navigation

    severity = "INFORMATIONAL"
    if is_blocked_app or is_blocked_site:
        severity = "CRITICAL"
    elif is_ai_tool:
        severity = "HIGH"
    elif event_type_str in ("EXAM_ENDED", "STUDENT_SUBMITTED", "CLIPBOARD_PASTE", "SEARCH"):
        severity = "MEDIUM"

    # Rebuild from capture order so offline delivery and duplicate receipts do not inflate risk.
    if event_type_str != "STUDENT_SUBMITTED" and part.risk_score is None:
        part.risk_score, part.risk_level = 0.0, "LOW"
    ws_payload = {
        "event_type": event_type_str,
        "event_id": req.event_id,
        "session_id": exam_session_id,
        "student_id": actual_student_id,
        "roll_number": roll_no,
        "student_name": student_name,
        "timestamp": dt_ts.isoformat(),
        "source": req.source,
        "severity": severity,
        "received_at": now_utc.isoformat(),
        "data": {key: data_obj[key] for key in ("application", "domain") if key in data_obj},
    }

    if (severity != "INFORMATIONAL"
            and (not is_blocked_app or session.notify_on_blocked_app)
            and (not is_blocked_site or session.notify_on_blocked_website)):
        enqueue_notification(db, session, ws_payload)

    try:
        db.add(evt)
        db.flush()
        if event_type_str in LIVE_TYPES and default_analysis_service.risk_engine and observed_ai_navigation:
            update_live_score(db, part, session, observed_ai_navigation, default_analysis_service.risk_engine, evt)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing_evt = db.get(EventDB, req.event_id)
        if existing_evt is None:
            raise
        return duplicate_response(existing_evt)

    return EventIngestResponse(

        status="success",
        event_id=req.event_id,
        processed_at=now_utc.isoformat(),
    )



class SubmitRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=64)
    timestamp: str


@router.post("/events/submit", response_model=EventIngestResponse)
def submit_participation(req: SubmitRequest, db: Session = Depends(get_db),
                               part: StudentExamSessionDB = Depends(require_participation)):
    from pydantic import ValidationError

    try:
        event = EventIngestRequest(
            event_id=req.event_id, timestamp=req.timestamp, session_id=part.exam_session_id,
            student_id=part.student_id, event_type="STUDENT_SUBMITTED", source="student_client_gui",
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Invalid submission event") from exc
    return ingest_event(event, db, part)


@router.get("/events/context")
def monitoring_context(db: Session = Depends(get_db),
                       part: StudentExamSessionDB = Depends(require_participation)):
    exam = part.exam_session
    if part.submitted_at or ExamSessionService(db).calculate_session_status(exam) != "ACTIVE":
        raise HTTPException(status_code=409, detail="Exam is closed to monitoring")
    return {"session_id": exam.session_id, "student_id": part.student_id,
            "roll_number": part.student.roll_number, "exam_name": exam.session_name,
            "capture_upload_token": capture_upload_token(part, "browser"),
            "blocked_websites": exam.blocked_websites or [], "enforcement_mode": exam.enforcement_mode,
            "exam_end_time_iso": as_utc(exam.end_time).isoformat(),
            "server_time_iso": datetime.now(timezone.utc).isoformat()}


DESKTOP_HEARTBEAT_WRITE_SECONDS = 18
BROWSER_HEARTBEAT_WRITE_SECONDS = 25


def heartbeat_health(req, part):
    health = dict(part.capture_health or {})
    if req.source == "desktop":
        previous = health.get("desktop", {})
        health["desktop"] = {
            "ready_sensors": sorted(set(req.ready_sensors)),
            "lost_events": max(previous.get("lost_events", 0), req.lost_events),
        }
    else:
        health["browser_lost_events"] = max(health.get("browser_lost_events", 0), req.lost_events)
    if req.pending_events is not None and req.rejected_events is not None:
        delivery = dict(health.get("delivery", {}))
        delivery[req.source] = {"pending": req.pending_events, "rejected": req.rejected_events}
        health["delivery"] = delivery
    return health


def heartbeat_due(req, part, now):
    last_seen = part.last_heartbeat if req.source == "desktop" else part.browser_last_seen
    window = DESKTOP_HEARTBEAT_WRITE_SECONDS if req.source == "desktop" else BROWSER_HEARTBEAT_WRITE_SECONDS
    return (last_seen is None or (now - as_utc(last_seen)).total_seconds() >= window
            or heartbeat_health(req, part) != (part.capture_health or {}))


@router.post("/events/heartbeat", response_model=HeartbeatPingResponse)
def ping_heartbeat(req: HeartbeatPingRequest, db: Session = Depends(get_db),
                   part: StudentExamSessionDB = Depends(require_participation)):
    exam = part.exam_session
    if (req.exam_session_id != exam.session_id or req.student_id != part.student_id
            or (req.monitoring_session_id and req.monitoring_session_id != part.monitoring_session_id)):
        raise HTTPException(status_code=403, detail="Heartbeat identity does not match participation")
    service = ExamSessionService(db)
    now = datetime.now(timezone.utc)
    current = service.calculate_session_status(exam)
    if not part.submitted_at and current == "ACTIVE" and heartbeat_due(req, part, now):
        exam, part = lock_exam_and_participation(db, part)
        current = service.calculate_session_status(exam)
        if not part.submitted_at and current == "ACTIVE" and heartbeat_due(req, part, now):
            if req.source == "desktop":
                part.last_heartbeat = now
            else:
                part.browser_last_seen = now
            part.capture_health = heartbeat_health(req, part)
            db.commit()
    return HeartbeatPingResponse(status="success", session_status=current,
                                 message=service.monitoring_status(part, current))

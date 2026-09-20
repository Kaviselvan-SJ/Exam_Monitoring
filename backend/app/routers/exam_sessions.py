import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from db.session import get_db
from models.db_models import StaffUser, Student, StudentExamSessionDB, EventDB, PredictionDB, LLMReviewDB
from schemas.exam_session import (
    CreateExamSessionRequest,
    ExamSessionResponse,
    StudentJoinRequest,
    ForceEndSessionRequest,
    UpdateStudentReviewRequest,
)
from services.exam_session_service import ExamSessionService
from services.analysis_service import SessionAnalysisService
from services.llm_service import LLMDecisionSupportService
from utils.security import get_current_user, get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/exam-sessions", tags=["Exam Sessions"])


@router.post("", response_model=ExamSessionResponse, status_code=status.HTTP_201_CREATED)
def create_exam_session(
    req: CreateExamSessionRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Faculty endpoint to create a new examination session."""
    faculty_id = current_user.get("user_id", "FACULTY-001")
    service = ExamSessionService(db)
    try:
        session_dict = service.create_session(
            session_name=req.session_name,
            session_code=req.session_code,
            exam_type=req.exam_type,
            description=req.description,
            start_date=req.start_date,
            start_time=req.start_time,
            end_date=req.end_date,
            end_time=req.end_time,
            faculty_id=faculty_id,
            timezone_name=req.timezone,
            blocked_applications=req.blocked_applications,
            blocked_websites=req.blocked_websites,
            enforcement_mode=req.enforcement_mode,
            notify_on_blocked_app=req.notify_on_blocked_app,
            notify_on_blocked_website=req.notify_on_blocked_website,
            notify_on_exam_ended=req.notify_on_exam_ended,
            exam_question=req.exam_question,
        )

        return ExamSessionResponse(**session_dict)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=List[ExamSessionResponse])
def list_exam_sessions(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_optional),
):
    """List examination sessions filtered by status and role-based faculty scoping."""
    service = ExamSessionService(db)
    faculty_id = None
    if current_user and current_user.get("role") not in ("ADMIN", "SYSTEM"):
        faculty_id = current_user.get("user_id")
    sessions = service.repo.list_exam_sessions(status=status_filter, faculty_id=faculty_id)
    return [ExamSessionResponse(**service.format_session_dict(s)) for s in sessions]


@router.get("/{session_id}", response_model=ExamSessionResponse)
def get_exam_session(session_id: str, db: Session = Depends(get_db)):
    """Retrieve details and live statistics for a specific examination session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")
    return ExamSessionResponse(**service.format_session_dict(session))


@router.post("/{session_id}/end", response_model=ExamSessionResponse)
def force_end_exam_session(
    session_id: str,
    req: ForceEndSessionRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Faculty force-end an active examination session immediately."""
    faculty_id = current_user.get("user_id", "FACULTY-001")
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    updated = service.repo.update_session_status(
        session.session_id,
        status="ENDED",
        ended_by=faculty_id,
        end_reason=req.reason or "FACULTY_TERMINATED",
    )

    service.repo.log_audit_event(
        actor_id=faculty_id,
        actor_role="FACULTY",
        action="FACULTY_TERMINATED_SESSION",
        exam_session_id=session.session_id,
        details={"reason": req.reason},
    )

    return ExamSessionResponse(**service.format_session_dict(updated))


@router.get("/{session_id}/students")
def get_session_students(session_id: str, db: Session = Depends(get_db)):
    """Retrieve participating students for an examination session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    participations = service.repo.get_students_for_session(session.session_id)
    results = []
    for p in participations:
        student = db.query(Student).filter(Student.student_id == p.student_id).first()
        results.append({
            "student_id": p.student_id,
            "roll_number": student.roll_number if student else p.student_id,
            "name": student.name if student else "Unknown Student",
            "monitoring_session_id": p.monitoring_session_id,
            "login_time": p.login_time.isoformat() if p.login_time else None,
            "monitoring_status": p.monitoring_status,
            "last_heartbeat": p.last_heartbeat.isoformat() if p.last_heartbeat else None,
            "events_count": p.events_count,
            "risk_score": p.risk_score or 0.0,
            "risk_level": p.risk_level or "LOW",
            "ml_predicted_label": p.ml_predicted_label or "NORMAL",
            "review_status": p.review_status,
            "review_notes": p.review_notes,
        })
    return results


@router.get("/{session_id}/students/{student_id}")
def get_student_session_details(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Retrieve student monitoring summary within a specific exam session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    part = service.repo.get_student_session(session.session_id, student_id)
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student participation record not found.")

    student = db.query(Student).filter(Student.student_id == student_id).first()
    return {
        "exam_session_id": session.session_id,
        "session_code": session.session_code,
        "session_name": session.session_name,
        "student_id": part.student_id,
        "roll_number": student.roll_number if student else part.student_id,
        "student_name": student.name if student else "Student",
        "monitoring_session_id": part.monitoring_session_id,
        "login_time": part.login_time.isoformat() if part.login_time else None,
        "monitoring_status": part.monitoring_status,
        "last_heartbeat": part.last_heartbeat.isoformat() if part.last_heartbeat else None,
        "events_count": part.events_count,
        "risk_score": part.risk_score or 0.0,
        "risk_level": part.risk_level or "LOW",
        "ml_predicted_label": part.ml_predicted_label or "NORMAL",
        "review_status": part.review_status,
        "review_notes": part.review_notes,
    }


@router.get("/{session_id}/students/{student_id}/timeline")
def get_student_event_timeline(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Retrieve chronological event timeline for student in session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    student_obj = db.query(Student).filter(
        (Student.student_id == student_id) | (Student.roll_number == student_id)
    ).first()

    target_ids = [student_id]
    if student_obj:
        target_ids.extend([student_obj.student_id, student_obj.roll_number])

    events = db.query(EventDB).filter(
        EventDB.exam_session_id == session.session_id,
        EventDB.student_id.in_(target_ids)
    ).order_by(EventDB.timestamp.asc()).all()

    return [
        {
            "event_id": e.event_id,
            "session_id": session.session_id,
            "student_id": e.student_id,
            "timestamp": e.timestamp.isoformat(),
            "event_type": e.event_type,
            "source": e.source,
            "data": e.data,
        }
        for e in events
    ]


@router.get("/{session_id}/students/{student_id}/analysis")
def get_student_analysis(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Trigger automated feature extraction, ML inference, and risk scoring for student in session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    student_obj = db.query(Student).filter(
        (Student.student_id == student_id) | (Student.roll_number == student_id)
    ).first()

    target_ids = [student_id]
    if student_obj:
        target_ids.extend([student_obj.student_id, student_obj.roll_number])

    events = db.query(EventDB).filter(
        EventDB.exam_session_id == session.session_id,
        EventDB.student_id.in_(target_ids)
    ).order_by(EventDB.timestamp.asc()).all()

    raw_events = [
        {
            "event_id": e.event_id,
            "session_id": session.session_id,
            "student_id": e.student_id,
            "timestamp": e.timestamp.isoformat(),
            "event_type": e.event_type,
            "source": e.source,
            "data": e.data,
        }
        for e in events
    ]

    analysis_service = SessionAnalysisService(db)
    res = analysis_service.analyze_session_events(session.session_id, student_id, raw_events)
    return res



@router.get("/{session_id}/students/{student_id}/llm-review")
def get_student_llm_review(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Retrieve existing stored AI-assisted secondary review."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    student_obj = db.query(Student).filter(
        (Student.student_id == student_id) | (Student.roll_number == student_id)
    ).first()
    actual_student_id = student_obj.student_id if student_obj else student_id

    review = service.repo.get_llm_review(session.session_id, actual_student_id)
    if not review:
        return None

    evidence = review.evidence or {}
    alt_exps = review.alternative_explanations.split("\n") if isinstance(review.alternative_explanations, str) else review.alternative_explanations
    return {
        "session_id": review.exam_session_id,
        "student_id": review.student_id,
        "exam_question": session.exam_question,
        "assessment": review.assessment,
        "observations": evidence.get("observations", []),
        "relevant_events": evidence.get("relevant_events", []),
        "potential_concerns": evidence.get("potential_concerns", []),
        "alternative_explanations": alt_exps,
        "limitations": evidence.get("limitations", []),
        "evidence_summary": evidence.get("evidence_summary", {}),
        "requires_staff_review": evidence.get("requires_staff_review", True),
        "confidence": review.confidence,
        "uncertainty": review.uncertainty,
        "recommended_action": review.recommended_action,
        "created_at": review.created_at.isoformat() if review.created_at else None,
    }


@router.post("/{session_id}/students/{student_id}/llm-review")
def request_student_llm_review(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Faculty action to request AI-assisted secondary review with real telemetry logs and actual lab question."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    student_obj = db.query(Student).filter(
        (Student.student_id == student_id) | (Student.roll_number == student_id)
    ).first()
    roll_number = student_obj.roll_number if student_obj else student_id
    student_name = student_obj.name if student_obj else "Candidate"
    actual_student_id = student_obj.student_id if student_obj else student_id

    # Retrieve all student events for this session
    target_ids = [student_id]
    if student_obj:
        target_ids.extend([student_obj.student_id, student_obj.roll_number])

    events = db.query(EventDB).filter(
        EventDB.exam_session_id == session.session_id,
        EventDB.student_id.in_(target_ids)
    ).order_by(EventDB.timestamp.asc()).all()

    # Categorize telemetry evidence
    timeline_summary = []
    application_events = []
    browser_events = []
    clipboard_events = []
    file_events = []
    blocked_app_events = []
    blocked_site_events = []

    for e in events:
        entry = {
            "timestamp": e.timestamp.strftime("%H:%M:%S"),
            "event_type": e.event_type,
            "source": e.source,
            "data": e.data,
        }
        timeline_summary.append(entry)

        etype = e.event_type.upper()
        if "PROCESS" in etype or "WINDOW" in etype or "APPLICATION" in etype:
            application_events.append(entry)
        if "BROWSER" in etype or "SEARCH" in etype or "URL" in etype or "PAGE" in etype:
            browser_events.append(entry)
        if "CLIPBOARD" in etype or "COPY" in etype or "PASTE" in etype:
            clipboard_events.append(entry)
        if "FILE" in etype:
            file_events.append(entry)
        if "BLOCKED_APPLICATION" in etype or (e.data and e.data.get("is_blocked")):
            blocked_app_events.append(entry)
        if "BLOCKED_WEBSITE" in etype or (e.data and e.data.get("is_blocked_site")):
            blocked_site_events.append(entry)

    analysis_data = get_student_analysis(session_id=session.session_id, student_id=student_id, db=db)

    from services.llm_service import LLMReviewRequest
    review_req = LLMReviewRequest(
        session_id=session.session_id,
        session_code=session.session_code,
        session_name=session.session_name,
        exam_question=session.exam_question,
        student_id=actual_student_id,
        roll_number=roll_number,
        student_name=student_name,
        risk_score=float(analysis_data.get("risk_score", 0.0)),
        risk_level=str(analysis_data.get("risk_level", "LOW")),
        ml_predicted_label=str(analysis_data.get("ml_predicted_label", "NORMAL")),
        indicators=analysis_data.get("indicators", []),
        features=analysis_data.get("features", {}),
        timeline_summary=timeline_summary[:50],
        application_events=application_events[:30],
        browser_events=browser_events[:30],
        clipboard_events=clipboard_events[:30],
        file_events=file_events[:30],
        blocked_app_events=blocked_app_events,
        blocked_site_events=blocked_site_events,
    )

    llm_service = LLMDecisionSupportService()
    res = llm_service.generate_review(review_req)

    # Persist review to database
    alt_exp_str = "\n".join(res.alternative_explanations) if isinstance(res.alternative_explanations, list) else str(res.alternative_explanations)
    evidence_payload = {
        "observations": res.observations,
        "relevant_events": res.relevant_events,
        "potential_concerns": res.potential_concerns,
        "limitations": res.limitations,
        "evidence_summary": res.evidence_summary,
        "requires_staff_review": res.requires_staff_review,
        "exam_question": session.exam_question,
    }

    service.repo.save_llm_review(
        exam_session_id=session.session_id,
        student_id=actual_student_id,
        assessment=res.assessment,
        evidence=evidence_payload,
        alternative_explanations=alt_exp_str,
        confidence=res.confidence,
        uncertainty=res.uncertainty,
        recommended_action=res.recommended_action,
    )

    service.repo.log_audit_event(
        actor_id="SYSTEM",
        actor_role="SYSTEM",
        action="LLM_ASSESSMENT_GENERATED",
        exam_session_id=session.session_id,
        student_id=actual_student_id,
        details={"risk_score": res.evidence_summary.get("risk_score"), "requires_review": res.requires_staff_review},
    )

    return res.model_dump()


@router.post("/{session_id}/students/{student_id}/review")
def update_student_review_status(
    session_id: str,
    student_id: str,
    req: UpdateStudentReviewRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Faculty records manual review status (UNREVIEWED, UNDER_REVIEW, REVIEWED, CLEARED, FLAGGED_FOR_FURTHER_REVIEW)."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    part = service.repo.get_student_session(session.session_id, student_id)
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student participation record not found.")

    part.review_status = req.review_status
    if req.notes:
        part.review_notes = req.notes
    db.commit()

    faculty_id = current_user.get("user_id", "FACULTY-001")
    service.repo.log_audit_event(
        actor_id=faculty_id,
        actor_role="FACULTY",
        action="FACULTY_REVIEWED",
        exam_session_id=session.session_id,
        student_id=student_id,
        details={"review_status": req.review_status, "notes": req.notes},
    )

    return {"status": "success", "review_status": req.review_status}


@router.delete("/{session_id}")
def delete_exam_session_endpoint(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Faculty permanently deletes an examination session and its associated student activity logs."""
    service = ExamSessionService(db)
    success = service.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")
    return {"status": "success", "message": f"Examination session '{session_id}' deleted successfully."}


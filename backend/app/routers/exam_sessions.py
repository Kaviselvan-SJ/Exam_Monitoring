import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.exc import IntegrityError
from typing import Any, Dict, List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from db.session import get_db
from utils.evidence import serialize_event
from models.db_models import Student, StudentExamSessionDB, EventDB, ExamSessionDB, Lab, LEGACY_INSTITUTION
from schemas.exam_session import (
    CreateExamSessionRequest,
    ExamRosterRequest,
    ExamSessionResponse,
    StudentJoinRequest,
    ForceEndSessionRequest,
    UpdateStudentReviewRequest,
    RequestStudentLLMReviewRequest,
)
from services.exam_session_service import ExamSessionService, as_utc
from services.analysis_service import default_analysis_service
from services.activity import exam_matches
from services.code_review import review_copies
from services.llm_service import LLMReviewRequest, default_llm_service, serialize_review, serialize_staff_decision
from utils.security import get_current_user, require_exam_access, visible_exams, visible_labs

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
    if req.lab_id:
        if db.scalar(select(Lab.lab_id).where(Lab.lab_id == req.lab_id, visible_labs(current_user))) is None:
            raise HTTPException(status_code=404, detail="Lab not found")
    elif current_user["institution_id"] != LEGACY_INSTITUTION:
        raise HTTPException(status_code=422, detail="A lab is required")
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
            faculty_id=faculty_id, institution_id=current_user["institution_id"], lab_id=req.lab_id,
            timezone_name=req.timezone,
            blocked_applications=req.blocked_applications,
            blocked_websites=req.blocked_websites,
            enforcement_mode=req.enforcement_mode,
            notify_on_blocked_app=req.notify_on_blocked_app,
            notify_on_blocked_website=req.notify_on_blocked_website,
            notify_on_exam_ended=req.notify_on_exam_ended,
            capture_clipboard_text=req.capture_clipboard_text,
            exam_question=req.exam_question,
        )

        return ExamSessionResponse(**session_dict)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Exam could not be created with that code") from exc


@router.get("", response_model=List[ExamSessionResponse])
def list_exam_sessions(
    status_filter: Optional[str] = Query(None, alias="status"),
    lab_id: Optional[str] = Query(None, max_length=64),
    search: Optional[str] = Query(None, max_length=100),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    service = ExamSessionService(db)
    query = select(ExamSessionDB).where(visible_exams(current_user)).options(
        joinedload(ExamSessionDB.lab),
    )
    if lab_id:
        query = query.where(ExamSessionDB.lab_id == lab_id)
    if search:
        query = query.where(or_(ExamSessionDB.session_name.icontains(search, autoescape=True),
                                ExamSessionDB.session_code.icontains(search, autoescape=True)))
    now = datetime.now(timezone.utc)
    if status_filter == "ACTIVE":
        query = query.where(ExamSessionDB.status.notin_(("ENDED", "CANCELLED")),
                            ExamSessionDB.start_time <= now, ExamSessionDB.end_time > now)
    elif status_filter == "UPCOMING":
        query = query.where(ExamSessionDB.status.notin_(("ENDED", "CANCELLED")), ExamSessionDB.start_time > now)
    elif status_filter == "ENDED":
        query = query.where(or_(ExamSessionDB.status == "ENDED",
                                (ExamSessionDB.status != "CANCELLED") & (ExamSessionDB.end_time <= now)))
    elif status_filter == "CANCELLED":
        query = query.where(ExamSessionDB.status == "CANCELLED")
    elif status_filter:
        raise HTTPException(status_code=422, detail="Unknown examination status")
    query = query.order_by(ExamSessionDB.start_time.desc(), ExamSessionDB.session_id).offset(offset).limit(limit)
    exams = list(db.scalars(query))
    if not exams:
        return []
    part = StudentExamSessionDB
    totals = db.execute(select(
        part.exam_session_id,
        func.count().label("total_students"),
        func.sum(case((and_(part.submitted_at.is_(None), part.monitoring_status != "NOT_JOINED",
                            part.last_heartbeat >= now - timedelta(seconds=45)), 1), else_=0)).label("active_students"),
        func.sum(case((or_(part.review_status.in_(("UNDER_REVIEW", "FLAGGED_FOR_FURTHER_REVIEW")),
                           part.risk_score > 0.5), 1), else_=0)).label("requires_review"),
        func.sum(case((part.risk_score >= 0.65, 1), else_=0)).label("high_risk_signals"),
    ).where(part.exam_session_id.in_([exam.session_id for exam in exams])).group_by(part.exam_session_id)).mappings()
    counts = {row["exam_session_id"]: row for row in totals}
    return [ExamSessionResponse(**service.format_session_dict(exam, counts=counts.get(exam.session_id, {})))
            for exam in exams]


@router.get("/{session_id}", dependencies=[Depends(require_exam_access)], response_model=ExamSessionResponse)
def get_exam_session(session_id: str, db: Session = Depends(get_db)):
    """Retrieve details and live statistics for a specific examination session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")
    return ExamSessionResponse(**service.format_session_dict(session))


@router.post("/{session_id}/end", dependencies=[Depends(require_exam_access)], response_model=ExamSessionResponse)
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

    if updated is None:
        raise HTTPException(status_code=404, detail="Exam session not found")

    return ExamSessionResponse(**service.format_session_dict(updated))


@router.get("/{session_id}/students", dependencies=[Depends(require_exam_access)])
def get_session_students(session_id: str, db: Session = Depends(get_db)):
    """Retrieve participating students for an examination session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    participations = service.repo.get_students_for_session(session.session_id)
    results = []
    exam_status = service.calculate_session_status(session)
    for p in participations:
        student = p.student
        results.append({
            "student_id": p.student_id,
            "roll_number": student.roll_number if student else p.student_id,
            "name": student.name if student else "Unknown Student",
            "monitoring_session_id": p.monitoring_session_id,
            "login_time": p.login_time.isoformat() if p.login_time else None,
            "monitoring_status": service.monitoring_status(p, exam_status),
            "capture_health": p.capture_health,
            "browser_last_seen": p.browser_last_seen.isoformat() if p.browser_last_seen else None,
            "submitted_at": p.submitted_at.isoformat() if p.submitted_at else None,
            "last_heartbeat": p.last_heartbeat.isoformat() if p.last_heartbeat else None,
            "events_count": p.events_count,
            "risk_score": p.risk_score,
            "risk_level": p.risk_level,
            "ml_predicted_label": p.ml_predicted_label,
            "review_status": p.review_status,
            "review_notes": p.review_notes,
        })
    return results


@router.post("/{session_id}/students", status_code=201)
def assign_roster_student(req: ExamRosterRequest, db: Session = Depends(get_db),
                          exam=Depends(require_exam_access)):
    service = ExamSessionService(db)
    if service.calculate_session_status(exam) in ("ENDED", "CANCELLED"):
        raise HTTPException(status_code=409, detail="The exam roster is closed")
    student = db.scalar(select(Student).where(Student.roll_number == req.roll_number.strip(),
                                              Student.institution_id == exam.institution_id))
    if student is None:
        raise HTTPException(status_code=404, detail="Provisioned student not found")
    try:
        participation = service.repo.enroll_student_in_session(exam.session_id, student.student_id, joined=False)
    except IntegrityError:
        db.rollback()
        participation = service.repo.get_student_session(exam.session_id, student.student_id)
        if participation is None:
            raise
    return {"student_id": participation.student_id, "monitoring_session_id": participation.monitoring_session_id}


@router.get("/{session_id}/students/{student_id}", dependencies=[Depends(require_exam_access)])
def get_student_session_details(session_id: str, student_id: str, db: Session = Depends(get_db)):
    """Retrieve student monitoring summary within a specific exam session."""
    service = ExamSessionService(db)
    session = service.repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    part = service.repo.get_student_session(session.session_id, student_id)
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student participation record not found.")

    student = part.student
    return {
        "exam_session_id": session.session_id,
        "session_code": session.session_code,
        "session_name": session.session_name,
        "student_id": part.student_id,
        "roll_number": student.roll_number if student else part.student_id,
        "student_name": student.name if student else "Student",
        "name": student.name if student else "Student",
        "monitoring_session_id": part.monitoring_session_id,
        "login_time": part.login_time.isoformat() if part.login_time else None,
        "monitoring_status": service.monitoring_status(part, service.calculate_session_status(session)),
        "capture_health": part.capture_health,
        "last_heartbeat": part.last_heartbeat.isoformat() if part.last_heartbeat else None,
        "events_count": part.events_count,
        "risk_score": part.risk_score,
        "risk_level": part.risk_level,
        "ml_predicted_label": part.ml_predicted_label,
        "review_status": part.review_status,
        "review_notes": part.review_notes,
    }


def student_participation(service: ExamSessionService, exam_id: str, student_id: str):
    participation = service.repo.get_student_session(exam_id, student_id)
    if participation is None:
        raise HTTPException(status_code=404, detail="Student participation not found")
    return participation


def student_events(db: Session, part: StudentExamSessionDB, cutoff: Optional[datetime] = None):
    query = select(EventDB).where(
        EventDB.exam_session_id == part.exam_session_id, EventDB.student_id == part.student_id,
    )
    if cutoff:
        query = query.where(EventDB.created_at <= cutoff)
    rows = db.scalars(query.order_by(EventDB.timestamp, EventDB.event_id))
    return [serialize_event(row, include_clipboard_text=part.exam_session.capture_clipboard_text) for row in rows]


TIMELINE_CATEGORIES = {
    "CLIPBOARD": ("CLIPBOARD_COPY", "CLIPBOARD_PASTE"),
    "APPLICATION": ("PROCESS_START", "PROCESS_STARTED", "PROCESS_STOP", "PROCESS_STOPPED",
                    "WINDOW_ACTIVE", "WINDOW_FOCUS", "BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED"),
    "BROWSER": ("DOMAIN_VISIT", "TAB_UPDATE", "SEARCH", "SEARCH_QUERY", "AI_TOOL_INTERACTION",
                "AI_DOMAIN_INTERACTION", "BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED"),
    "RESTRICTIONS": ("BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED",
                     "BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED"),
    "WINDOW": ("WINDOW_ACTIVE", "WINDOW_FOCUS"),
    "FILE": ("FILE_CREATE", "FILE_MODIFY", "FILE_DELETE", "FILE_RENAME"),
    "SEARCH": ("SEARCH", "SEARCH_QUERY"),
    "AI": ("AI_TOOL_INTERACTION", "AI_DOMAIN_INTERACTION"),
}


@router.get("/{session_id}/students/{student_id}/timeline")
def get_student_event_timeline(student_id: str, limit: int = Query(100, ge=1, le=200),
                               order: Literal["asc", "desc"] = "asc",
                               category: Optional[str] = None,
                               event: Optional[List[str]] = Query(None, max_length=40),
                               after_time: Optional[datetime] = None,
                               after_event: Optional[str] = Query(None, max_length=64),
                               db: Session = Depends(get_db), exam=Depends(require_exam_access)):
    part = student_participation(ExamSessionService(db), exam.session_id, student_id)
    query = select(EventDB).where(
        EventDB.exam_session_id == part.exam_session_id, EventDB.student_id == part.student_id,
    )
    if event:
        query = query.where(EventDB.event_id.in_(event))
    elif category:
        if category not in TIMELINE_CATEGORIES:
            raise HTTPException(status_code=422, detail="Unknown timeline category")
        query = query.where(EventDB.event_type.in_(TIMELINE_CATEGORIES[category]))
    if (after_time is None) != (after_event is None):
        raise HTTPException(status_code=422, detail="Both cursor components are required")
    if after_time is not None:
        if after_time.utcoffset() is None:
            raise HTTPException(status_code=422, detail="The timeline cursor requires a timezone")
        after_time = as_utc(after_time)
        if order == "desc":
            query = query.where(or_(EventDB.timestamp < after_time,
                                    and_(EventDB.timestamp == after_time, EventDB.event_id < after_event)))
        else:
            query = query.where(or_(EventDB.timestamp > after_time,
                                    and_(EventDB.timestamp == after_time, EventDB.event_id > after_event)))
    sorting = (EventDB.timestamp.desc(), EventDB.event_id.desc()) if order == "desc" else (EventDB.timestamp, EventDB.event_id)
    rows = db.scalars(query.order_by(*sorting).limit(limit))
    return [serialize_event(row, include_clipboard_text=exam.capture_clipboard_text) for row in rows]


@router.get("/{session_id}/students/{student_id}/analysis")
def get_student_analysis(student_id: str, db: Session = Depends(get_db),
                         exam=Depends(require_exam_access)):
    service = ExamSessionService(db)
    part = student_participation(service, exam.session_id, student_id)
    events = student_events(db, part)
    result = default_analysis_service.analyze_session_events(
        exam.session_id, part.student_id, events, shared_ids=exam_matches(db, exam, events))
    result["monitoring_status"] = service.monitoring_status(part, service.calculate_session_status(exam))
    return result


@router.get("/{session_id}/students/{student_id}/review-history")
def get_review_history(student_id: str, db: Session = Depends(get_db),
                       exam=Depends(require_exam_access)):
    service = ExamSessionService(db)
    part = student_participation(service, exam.session_id, student_id)
    return {
        "reviews": [{"review_id": row.review_id, "created_at": as_utc(row.created_at).isoformat(),
                     "provenance": (row.evidence or {}).get("provenance")}
                    for row in service.repo.list_llm_reviews(exam.session_id, part.student_id)],
        "staff_decisions": [serialize_staff_decision(row)
                            for row in service.repo.list_staff_reviews(exam.session_id, part.student_id)],
    }


@router.get("/{session_id}/students/{student_id}/llm-review")
def get_student_llm_review(student_id: str, review_id: Optional[str] = None,
                           db: Session = Depends(get_db), exam=Depends(require_exam_access)):
    service = ExamSessionService(db)
    part = student_participation(service, exam.session_id, student_id)
    reviews = service.repo.list_llm_reviews(exam.session_id, part.student_id)
    if review_id:
        for row in reviews:
            if row.review_id == review_id:
                return serialize_review(row)
        raise HTTPException(status_code=404, detail="Review revision not found")
    return serialize_review(reviews[0]) if reviews else None


@router.post("/{session_id}/students/{student_id}/llm-review")
def request_student_llm_review(student_id: str, req: Optional[RequestStudentLLMReviewRequest] = None,
                               db: Session = Depends(get_db), exam=Depends(require_exam_access),
                               current_user: Dict[str, Any] = Depends(get_current_user)):
    service = ExamSessionService(db)
    part = student_participation(service, exam.session_id, student_id)
    captured_at = datetime.now(timezone.utc)
    events = student_events(db, part, captured_at)
    reference = req.reference_code if req else None
    if reference is not None and (not exam.capture_clipboard_text or not reference.strip()):
        raise HTTPException(status_code=422, detail="Reference matching requires clipboard excerpts and nonempty code")
    target_question = ((req.exam_question or "").strip() if req else "") or exam.exam_question
    shared_ids = exam_matches(db, exam, events, captured_at)
    analysis = default_analysis_service.analyze_session_events(
        exam.session_id, part.student_id, events, shared_ids=shared_ids, reference_code=reference)
    comparisons = review_copies(events, target_question, exam.blocked_applications, reference, shared_ids)
    # Strip excerpts before building any local or external review request.
    for event in events:
        event["data"].pop("clipboard_excerpt", None)
    if analysis["analysis_status"] != "READY":
        raise HTTPException(status_code=409, detail=analysis["explanation"])

    # Keep the copy and its context together even in long sessions.
    examples = comparisons[:5]
    context_ids = {identifier for item in examples for identifier in item["ids"]}
    findings = {event_id for rule in analysis["indicators"] for event_id in rule["evidence_event_ids"]}
    priority = {event_id for rule in analysis["indicators"] if rule["type"] in (
        "SHARED_CODE", "REFERENCE_MATCH", "CODE_COPY", "WEB_THEN_COPY", "COPY_THEN_EDIT", "SUBSTANTIAL_PASTE"
    ) for event_id in rule["evidence_event_ids"]}
    matches = {event_id for rule in analysis["indicators"] if rule["type"] in ("SHARED_CODE", "REFERENCE_MATCH")
               for event_id in rule["evidence_event_ids"]}
    ordered = sorted(events, key=lambda event: (
        event["event_id"] in context_ids, event["event_id"] in matches, event["event_id"] in priority,
        event["event_id"] in findings, event["timestamp"], event["event_id"]
    ), reverse=True)
    selected = sorted(ordered[:100], key=lambda event: (event["timestamp"], event["event_id"]))
    blocked_app_events = [e for e in selected if e["event_type"] in ("BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED")]
    blocked_site_events = [e for e in selected if e["event_type"] in ("BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED")]
    review_req = LLMReviewRequest(
        session_id=exam.session_id, session_code=exam.session_code, session_name=exam.session_name,
        exam_question=target_question, student_id=part.student_id, roll_number=part.student.roll_number,
        student_name=part.student.name, risk_score=analysis["risk_score"], risk_level=analysis["risk_level"],
        ml_predicted_label=analysis["ml_predicted_label"], indicators=analysis["indicators"],
        features=analysis["features"], timeline_summary=selected,
        code_comparisons=[{key: value for key, value in item.items() if key != "source"} for item in examples],
        review_summary=analysis["review_summary"], ml_is_anomaly=analysis["ml_is_anomaly"],
        application_events=[e for e in selected if e["event_type"].startswith(("PROCESS", "WINDOW"))],
        browser_events=[e for e in selected if e["source"] == "browser_extension"
                        or e["event_type"] in ("DOMAIN_VISIT", "AI_TOOL_INTERACTION", "SEARCH", "SEARCH_QUERY")],
        clipboard_events=[e for e in selected if e["event_type"].startswith("CLIPBOARD")],
        file_events=[e for e in selected if e["event_type"].startswith("FILE")],
        blocked_app_events=blocked_app_events, blocked_site_events=blocked_site_events,
    )
    # Release the read transaction during the network call. Keep coverage tied to
    # the snapshot and recheck exam access and participation before saving.
    status_at_capture = service.monitoring_status(part, service.calculate_session_status(exam))
    health_at_capture = part.capture_health
    participation_id = part.id
    db.rollback()
    res = default_llm_service.generate_review(review_req)
    if examples:
        best = examples[0]
        res.assessment = f"{best['finding']} {best['source']} " + res.assessment
        if best["rank"] >= 2 and best["restricted"] and best["owner_recorded"]:
            res.potential_concerns.insert(0, "Potential policy violation. A restricted app owned the clipboard "
                                            "when a possible answer was recorded.")
        res.recommended_action = ("Check the cited source against allowed resources and compare the excerpt "
                                  "with the submitted work. " + res.recommended_action)
        res.limitations.append("A clipboard owner may be an intermediary. Nearby windows and sites do not "
                               "prove origin. Static comparison cannot verify correctness or unauthorized use.")
    exam = require_exam_access(review_req.session_id, db, current_user)
    part = student_participation(service, exam.session_id, student_id)
    if part.id != participation_id:
        raise HTTPException(status_code=409, detail="Participation changed during assessment")
    by_id = {event["event_id"]: event for event in selected}
    references = []
    for citation in res.relevant_events:
        event_id = citation.get("event_id")
        if isinstance(event_id, str) and event_id in by_id:
            event = by_id[event_id]
            references.append({
                "event_id": event_id, "timestamp": event["timestamp"], "event": event["event_type"],
                "significance": str(citation.get("significance", ""))[:1000],
            })

    provenance = {
        "requester_id": current_user["user_id"], "provider": res.provider, "model": res.model,
        "snapshot_at": captured_at.isoformat(), "snapshot_event_ids": [event["event_id"] for event in events],
        "selected_event_ids": list(by_id), "total_events": len(events), "selected_events": len(selected),
        "analysis_version": analysis["analysis_version"], "prediction_model_version": analysis["model_version"],
        "monitoring_status": status_at_capture, "capture_health": health_at_capture,
        "fallback_reason": res.fallback_reason,
        "confidence_kind": "provider_reported_uncalibrated" if res.confidence is not None else None,
    }
    evidence_summary = {
        "total_events_analyzed": analysis["total_events"], "selected_events": len(selected),
        "risk_score": analysis["risk_score"], "risk_level": analysis["risk_level"],
        "review_summary": analysis["review_summary"],
        "rules_triggered_count": len(analysis["indicators"]),
        "reference_supplied": reference is not None,
        "code_comparison_count": len(comparisons),
        "code_comparisons": examples,
        **{key: analysis["features"].get(key, 0) for key in (
            "copy_count", "excerpt_count", "code_copy_count", "large_copy_count", "shared_code_count",
            "reference_match_count", "copy_then_edit_count", "web_then_copy_count", "ai_site_visit_count",
            "search_count", "paste_count", "substantial_paste_count",
        )},
        "blocked_application_violations": analysis["features"].get("blocked_app_count", 0),
        "blocked_website_violations": analysis["features"].get("blocked_site_count", 0),
    }
    review = service.repo.save_llm_review(
        exam_session_id=exam.session_id, student_id=part.student_id, assessment=res.assessment,
        evidence={
            "observations": res.observations, "relevant_events": references,
            "potential_concerns": res.potential_concerns, "limitations": res.limitations,
            "evidence_summary": evidence_summary, "requires_staff_review": True,
            "exam_question": target_question, "provenance": provenance, "analysis_snapshot": analysis,
        },
        alternative_explanations="\n".join(res.alternative_explanations), confidence=res.confidence,
        uncertainty=res.uncertainty, recommended_action=res.recommended_action[:255], commit=False,
    )
    service.repo.log_audit_event(
        actor_id=current_user["user_id"], actor_role=current_user["role"], action="LLM_ASSESSMENT_GENERATED",
        exam_session_id=exam.session_id, student_id=part.student_id,
        details={"review_id": review.review_id, "provider": res.provider, "model": res.model}, commit=False,
    )
    db.commit()
    return serialize_review(review)


@router.post("/{session_id}/students/{student_id}/review")
def update_student_review_status(student_id: str, req: UpdateStudentReviewRequest,
                                 db: Session = Depends(get_db), exam=Depends(require_exam_access),
                                 current_user: Dict[str, Any] = Depends(get_current_user)):
    service = ExamSessionService(db)
    part = student_participation(service, exam.session_id, student_id)
    part = db.scalar(select(StudentExamSessionDB).where(StudentExamSessionDB.id == part.id)
                     .with_for_update().execution_options(populate_existing=True))
    if part is None:
        raise HTTPException(status_code=404, detail="Student participation not found")
    review_id = req.assessment_id
    if review_id and not any(row.review_id == review_id
                             for row in service.repo.list_llm_reviews(exam.session_id, part.student_id)):
        raise HTTPException(status_code=404, detail="Review revision not found")
    previous = part.review_status
    part.review_status = req.review_status
    if "notes" in req.model_fields_set:
        part.review_notes = req.notes
    decision = service.repo.log_audit_event(
        actor_id=current_user["user_id"], actor_role=current_user["role"], action="FACULTY_REVIEWED",
        exam_session_id=exam.session_id, student_id=part.student_id,
        details={"previous_status": previous, "review_status": req.review_status,
                 "notes": part.review_notes, "assessment_id": review_id}, commit=False,
    )
    db.commit()
    return {"status": "success", "review_status": req.review_status, "decision_id": decision.log_id}


@router.delete("/{session_id}", dependencies=[Depends(require_exam_access)])
def delete_exam_session_endpoint(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    """Faculty permanently deletes an examination session and its associated student activity logs."""
    service = ExamSessionService(db)
    exam = service.repo.get_by_code_or_id(session_id)
    if exam is None:
        raise HTTPException(status_code=404, detail="Exam session not found")
    if service.calculate_session_status(exam) != "ENDED":
        raise HTTPException(status_code=409, detail="End the examination before deleting its data")
    service.repo.delete_exam_session(exam.session_id, actor=current_user)
    return {"status": "success", "message": "Examination data deleted."}

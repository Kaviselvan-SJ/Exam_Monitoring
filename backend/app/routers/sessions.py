from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from schemas.session import SessionStartRequest, SessionEndRequest, SessionResponse
from services.session_service import SessionService, default_session_service
from services.analysis_service import SessionAnalysisService, default_analysis_service
from services.llm_service import LLMDecisionSupportService, LLMReviewRequest, LLMReviewResponse, default_llm_service
from utils.security import require_legacy_admin

router = APIRouter(dependencies=[Depends(require_legacy_admin)], prefix="/sessions", tags=["Sessions"])


class HeartbeatRequest(BaseModel):
    client_timestamp: Optional[str] = None
    status: str = "ACTIVE"


class ReviewStatusRequest(BaseModel):
    status: str  # "Approved", "Flagged", "Under Audit"
    notes: Optional[str] = None


@router.post(
    "/start",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start an Authorized Examination Session",
)
async def start_session(
    req: SessionStartRequest,
    service: SessionService = Depends(lambda: default_session_service),
):
    """Start a new monitoring session for a student and examination."""
    return service.start_session(req)


@router.post(
    "/end",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    summary="End an Active Examination Session",
)
async def end_session(
    req: SessionEndRequest,
    service: SessionService = Depends(lambda: default_session_service),
):
    """End an active monitoring session and record completion timestamp."""
    return service.end_session(req)


@router.post(
    "/{session_id}/heartbeat",
    status_code=status.HTTP_200_OK,
    summary="Record Monitoring Client Heartbeat",
)
async def record_heartbeat(
    session_id: str,
    req: Optional[HeartbeatRequest] = None,
    service: SessionService = Depends(lambda: default_session_service),
):
    """Update last heartbeat timestamp for session monitoring health check."""
    session = service.get_session(session_id)
    now_iso = datetime.now(timezone.utc).isoformat()
    session.metadata["last_heartbeat"] = now_iso
    session.metadata["health_status"] = "ACTIVE"
    service.storage.save_session(session)
    return {"status": "success", "session_id": session_id, "heartbeat_at": now_iso}


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    summary="List All Examination Sessions for Faculty Dashboard",
)
async def list_sessions(
    service: SessionService = Depends(lambda: default_session_service),
    analysis_svc: SessionAnalysisService = Depends(lambda: default_analysis_service),
):
    """Retrieve all student sessions with risk metrics for the proctor dashboard."""
    raw_sessions = service.storage.list_sessions()

    results = []
    for s in raw_sessions:
        session_dict = s.model_dump() if hasattr(s, "model_dump") else dict(s)
        sid = session_dict.get("session_id", "UNKNOWN")
        st_id = session_dict.get("student_id", "UNKNOWN")

        # Run analysis pipeline snapshot
        events = service.get_session_events(sid)
        analysis = analysis_svc.analyze_session_events(sid, st_id, events)

        session_dict["risk_score"] = analysis.get("risk_score")
        session_dict["risk_level"] = analysis.get("risk_level")
        session_dict["ml_predicted_label"] = analysis.get("ml_predicted_label")
        session_dict["indicators"] = analysis.get("indicators", [])
        session_dict["review_status"] = session_dict.get("metadata", {}).get("review_status", "Pending")
        results.append(session_dict)

    return results


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve Session Metadata",
)
async def get_session(
    session_id: str,
    service: SessionService = Depends(lambda: default_session_service),
):
    """Retrieve details for a specific examination session."""
    return service.get_session(session_id)


@router.get(
    "/{session_id}/analysis",
    status_code=status.HTTP_200_OK,
    summary="Retrieve Automated Behavioral Analysis & Risk Score",
)
async def get_session_analysis(
    session_id: str,
    service: SessionService = Depends(lambda: default_session_service),
    analysis_svc: SessionAnalysisService = Depends(lambda: default_analysis_service),
):
    """Run data pipeline, feature extraction, ML inference, and risk engine for session."""
    session = service.get_session(session_id)
    events = service.get_session_events(session_id)
    return analysis_svc.analyze_session_events(session_id, session.student_id, events)


@router.post(
    "/{session_id}/review",
    status_code=status.HTTP_200_OK,
    summary="Update Proctor Review Status for Session",
)
async def update_review_status(
    session_id: str,
    req: ReviewStatusRequest,
    service: SessionService = Depends(lambda: default_session_service),
):
    """Update human faculty review status (Approved, Flagged, Under Audit)."""
    session = service.get_session(session_id)
    session.metadata["review_status"] = req.status
    if req.notes:
        session.metadata["review_notes"] = req.notes
    service.storage.save_session(session)
    return {"status": "success", "session_id": session_id, "review_status": req.status}


@router.post(
    "/{session_id}/llm-review",
    response_model=LLMReviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Invoke Secondary LLM Decision Support Review",
)
async def invoke_llm_review(
    session_id: str,
    service: SessionService = Depends(lambda: default_session_service),
    analysis_svc: SessionAnalysisService = Depends(lambda: default_analysis_service),
    llm_svc: LLMDecisionSupportService = Depends(lambda: default_llm_service),
):
    """Generate unbiased secondary decision support report using LLM analysis service."""
    session = service.get_session(session_id)
    events = service.get_session_events(session_id)
    analysis = analysis_svc.analyze_session_events(session_id, session.student_id, events)

    req = LLMReviewRequest(
        session_id=session_id,
        student_id=session.student_id, session_code=session_id, session_name=session.exam_id,
        roll_number=session.student_id, student_name=session.student_id,
        risk_score=analysis.get("risk_score"), risk_level=analysis.get("risk_level"),
        ml_predicted_label=analysis.get("ml_predicted_label"),
        indicators=analysis.get("indicators", []),
        features=analysis.get("features", {}),
        timeline_summary=events[:10],
    )
    return llm_svc.generate_review(req)

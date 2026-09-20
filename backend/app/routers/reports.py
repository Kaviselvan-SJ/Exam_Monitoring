import csv
import io
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from db.session import get_db
from models.db_models import EventDB, Student
from repositories.exam_session_repository import ExamSessionRepository
from services.analysis_service import SessionAnalysisService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get(
    "/{session_id}",
    status_code=status.HTTP_200_OK,
    summary="Get Complete Session Audit Report JSON",
)
def get_session_report(
    session_id: str,
    db: Session = Depends(get_db),
):
    """Retrieve full audit report combining student info, raw events, features, ML predictions, and explanations."""
    repo = ExamSessionRepository(db)
    session = repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    events = db.query(EventDB).filter(EventDB.exam_session_id == session.session_id).order_by(EventDB.timestamp.asc()).all()
    events_data = [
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

    analysis_svc = SessionAnalysisService(db)
    analysis = analysis_svc.analyze_session_events(session.session_id, "ALL_STUDENTS", events_data)

    report = {
        "report_id": f"REP-{session.session_id}",
        "session_id": session.session_id,
        "session_code": session.session_code,
        "session_name": session.session_name,
        "exam_type": session.exam_type,
        "status": session.status,
        "total_telemetry_events": len(events_data),
        "events": events_data,
        "analysis": analysis,
    }
    return report


@router.get(
    "/{session_id}/export",
    summary="Export Session Audit Log File (JSON or CSV)",
)
def export_session_report(
    session_id: str,
    format: str = Query("json", description="Export format: 'json' or 'csv'"),
    db: Session = Depends(get_db),
):
    """Export complete session log as a downloadable JSON or CSV report file."""
    repo = ExamSessionRepository(db)
    session = repo.get_by_code_or_id(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Exam session '{session_id}' not found.")

    events = db.query(EventDB).filter(EventDB.exam_session_id == session.session_id).order_by(EventDB.timestamp.asc()).all()
    events_data = [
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

    analysis_svc = SessionAnalysisService(db)
    analysis = analysis_svc.analyze_session_events(session.session_id, "ALL_STUDENTS", events_data)

    if format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Session ID", "Student ID", "Timestamp", "Source", "Event Type", "Payload Data"])

        for e in events_data:
            writer.writerow([
                e["session_id"],
                e["student_id"],
                e["timestamp"],
                e["source"],
                e["event_type"],
                json.dumps(e["data"]),
            ])

        content = output.getvalue()
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=session_{session.session_id}_report.csv"},
        )
    else:
        report = {
            "report_id": f"REP-{session.session_id}",
            "session_id": session.session_id,
            "session_code": session.session_code,
            "session_name": session.session_name,
            "exam_type": session.exam_type,
            "status": session.status,
            "total_telemetry_events": len(events_data),
            "events": events_data,
            "analysis": analysis,
        }
        content = json.dumps(report, indent=2)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=session_{session.session_id}_report.json"},
        )

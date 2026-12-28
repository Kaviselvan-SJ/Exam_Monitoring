import csv
import io
import json
from collections import Counter, defaultdict
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.session import SessionLocal, get_db
from models.db_models import EventDB, StudentExamSessionDB
from services.analysis_service import default_analysis_service
from services.activity import exam_matches, shared_code_ids
from services.exam_session_service import ExamSessionService, as_utc
from services.llm_service import serialize_review, serialize_staff_decision
from utils.evidence import serialize_event
from utils.security import require_exam_access

router = APIRouter(prefix="/reports", tags=["Reports"])


def report_events(db, exam, student_id=None):
    query = select(EventDB).where(EventDB.exam_session_id == exam.session_id)
    if student_id is not None:
        query = query.where(EventDB.student_id == student_id)
    rows = db.scalars(query.order_by(EventDB.timestamp, EventDB.event_id))
    return [serialize_event(row, include_clipboard_text=exam.capture_clipboard_text) for row in rows]


def session_report(db, exam, events):
    service = ExamSessionService(db)
    by_student = defaultdict(list)
    for row in events:
        by_student[row["student_id"]].append(row)
    student_ids = {part.student_id for part in service.repo.get_students_for_session(exam.session_id)}
    shared_ids = shared_code_ids(events)
    results = [
        default_analysis_service.analyze_session_events(exam.session_id, student_id, by_student[student_id], shared_ids=shared_ids)
        for student_id in sorted(student_ids | set(by_student))
    ]
    summary = {
        "student_count": len(results),
        "analysis_status_counts": dict(Counter(result["analysis_status"] for result in results)),
        "risk_level_counts": dict(Counter(result["risk_level"] for result in results if result["risk_level"])),
    }
    return {
        "report_id": f"REP-{exam.session_id}", "session_id": exam.session_id,
        "session_code": exam.session_code, "session_name": exam.session_name, "exam_type": exam.exam_type,
        "institution_id": exam.institution_id, "lab_id": exam.lab_id,
        "status": service.calculate_session_status(exam), "total_telemetry_events": len(events),
        "events": events, "analysis": summary, "student_analyses": results,
    }


@router.get("/{session_id}")
def get_session_report(db: Session = Depends(get_db), exam=Depends(require_exam_access)):
    return session_report(db, exam, report_events(db, exam))


@router.get("/{session_id}/export")
def export_session_report(format: Literal["json", "csv"] = "json",
                          db: Session = Depends(get_db), exam=Depends(require_exam_access)):
    exam_id = exam.session_id
    filename = f"session_{exam_id}_report.{format}"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    if format == "json":
        return Response(json.dumps(session_report(db, exam, report_events(db, exam))),
                        media_type="application/json", headers=headers)

    include_clipboard_text = exam.capture_clipboard_text

    def csv_rows():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Session ID", "Student ID", "Timestamp", "Source", "Event Type", "Payload Data"])
        yield output.getvalue()
        output.seek(0)
        output.truncate()
        with SessionLocal() as stream_db:
            query = select(EventDB).where(EventDB.exam_session_id == exam_id).order_by(
                EventDB.timestamp, EventDB.event_id,
            ).execution_options(yield_per=256)
            for partition in stream_db.scalars(query).partitions():
                for event in partition:
                    row = serialize_event(event, include_clipboard_text=include_clipboard_text)
                    cells = [row["session_id"], row["student_id"], row["timestamp"], row["source"], row["event_type"],
                             json.dumps(row["data"])]
                    writer.writerow(["'" + cell if cell.lstrip().startswith(("=", "+", "-", "@")) else cell
                                     for cell in cells])
                yield output.getvalue()
                output.seek(0)
                output.truncate()

    return StreamingResponse(csv_rows(), media_type="text/csv", headers=headers)


@router.get("/{session_id}/students/{student_id}/export")
def export_student_record(student_id: str, db: Session = Depends(get_db), exam=Depends(require_exam_access)):
    service = ExamSessionService(db)
    if service.calculate_session_status(exam) != "ENDED":
        raise HTTPException(status_code=409, detail="Student records are available after the exam ends")
    part = db.query(StudentExamSessionDB).filter_by(
        exam_session_id=exam.session_id, student_id=student_id,
    ).one_or_none()
    if part is None:
        raise HTTPException(status_code=404, detail="Student participation not found")
    events = report_events(db, exam, part.student_id)
    result = {
        "exam": {"id": exam.session_id, "name": exam.session_name, "status": "ENDED",
                 "institution_id": exam.institution_id, "lab_id": exam.lab_id},
        "student": {"id": part.student_id, "roll_number": part.student.roll_number, "name": part.student.name},
        "live_rule_risk_score": part.risk_score,
        "analysis": default_analysis_service.analyze_session_events(exam.session_id, part.student_id, events, shared_ids=exam_matches(db, exam, events)),
        "staff_review": {"status": part.review_status, "notes": part.review_notes},
        "staff_decisions": [serialize_staff_decision(row)
                            for row in service.repo.list_staff_reviews(exam.session_id, part.student_id)],
        "review_revisions": [serialize_review(row)
                             for row in service.repo.list_llm_reviews(exam.session_id, part.student_id)],
        "capture_health": part.capture_health,
        "submitted_at": as_utc(part.submitted_at).isoformat() if part.submitted_at else None,
        "evidence": events,
    }
    return Response(json.dumps(result), media_type="application/json",
                    headers={"Content-Disposition": "attachment; filename=student-evidence.json"})

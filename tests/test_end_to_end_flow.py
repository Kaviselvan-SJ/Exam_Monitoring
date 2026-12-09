import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

# Add backend/app to sys.path
backend_app_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "app"))
if backend_app_dir not in sys.path:
    sys.path.insert(0, backend_app_dir)

from main import app

from online_test_support import staff_headers, assign_student
from zoneinfo import ZoneInfo


def test_full_faculty_exam_session_end_to_end_flow(online_client):
    """Verify complete end-to-end data flow for faculty exam creation, student join, live telemetry streaming, risk analysis, LLM review, force-end, and audit reporting."""

    client = online_client
    staff_headers(client, email="faculty@institution.edu", password="FacultyPass123!")
    # 1. Staff / Faculty Login
    staff_resp = client.post(
        "/api/v1/auth/staff/login",
        json={
            "email": "faculty@institution.edu",
            "password": "FacultyPass123!",
        },
    )
    assert staff_resp.status_code == 200
    staff_data = staff_resp.json()
    staff_token = staff_data["token"]
    assert staff_token is not None

    # 2. Faculty Creates Examination Session (IST Schedule for current active window)
    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    
    unique_suffix = uuid.uuid4().hex[:6]
    sess_code = f"E2E_SESS_{unique_suffix}"
    create_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Python Lab Section {unique_suffix}",
            "session_code": sess_code,
            "exam_type": "Programming Lab",
            "description": "Integration test examination window",
            "start_date": today_str,
            "start_time": "12:00 AM",
            "end_date": today_str,
            "end_time": "11:59 PM",
            "timezone": "Asia/Kolkata",
        },
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert create_resp.status_code == 201
    created_sess = create_resp.json()
    session_id = created_sess["session_id"]
    assert created_sess["session_code"] == sess_code

    client.headers["Authorization"] = f"Bearer {staff_token}"
    assign_student(session_id, f"23CSE_{unique_suffix}", "Integration Test Student", "StudentPass123!")
    # 3. Student Joins Examination Session
    student_join_resp = client.post(
        "/api/v1/auth/student/login",
        json={
            "session_id": sess_code,
            "roll_number": f"23CSE_{unique_suffix}",
            "name": "Integration Test Student",
            "password": "StudentPass123!",
        },
    )
    assert student_join_resp.status_code == 200
    join_data = student_join_resp.json()
    assert join_data["status"] == "success"
    student_id = join_data["student_id"]

    student_headers = {"Authorization": "Bearer " + join_data["token"]}
    # 4. Stream Telemetry Events
    events_payload = [
        {
            "event_id": f"EVT-001-{session_id}-{unique_suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": "2026-08-23T12:00:00Z",
            "event_type": "WINDOW_FOCUS",
            "source": "windows_agent",
            "data": {"process_name": "Code.exe", "window_title": "exam_solution.py - Visual Studio Code"},
        },
        {
            "event_id": f"EVT-002-{session_id}-{unique_suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": "2026-08-23T12:01:00Z",
            "event_type": "CLIPBOARD_COPY",
            "source": "windows_agent",
            "data": {"text_length": 140, "application": "msedge.exe"},
        },
        {
            "event_id": f"EVT-003-{session_id}-{unique_suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": "2026-08-23T12:01:02Z",
            "event_type": "CLIPBOARD_PASTE",
            "source": "windows_agent",
            "data": {"text_length": 140, "application": "Code.exe"},
        },
        {
            "event_id": f"EVT-004-{session_id}-{unique_suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": "2026-08-23T12:02:00Z",
            "event_type": "SEARCH_QUERY",
            "source": "browser_extension",
            "data": {"search_engine": "Google", "query": "python array sorting algorithm example"},
        },
    ]

    for evt in events_payload:
        resp = client.post("/api/v1/events", json=evt, headers=student_headers)
        assert resp.status_code in (200, 201)

    # 5. Heartbeat Ping (Active Session)
    hb_resp = client.post(
        "/api/v1/events/heartbeat",
        headers=student_headers,
        json={"exam_session_id": session_id, "student_id": student_id, "status": "MONITORING"},
    )
    assert hb_resp.status_code == 200
    assert hb_resp.json()["session_status"] == "ACTIVE"

    # 6. Retrieve Session Analysis (Pipeline + ML + Risk Engine)
    analysis_resp = client.get(f"/api/v1/exam-sessions/{session_id}/students/{student_id}/analysis")
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    assert "risk_score" in analysis
    assert "risk_level" in analysis

    # 7. Trigger LLM Secondary Review
    llm_resp = client.post(f"/api/v1/exam-sessions/{session_id}/students/{student_id}/llm-review")
    assert llm_resp.status_code == 200
    llm_data = llm_resp.json()
    assert "assessment" in llm_data
    assert "alternative_explanations" in llm_data

    # 8. Record Faculty Review Status
    review_resp = client.post(
        f"/api/v1/exam-sessions/{session_id}/students/{student_id}/review",
        json={"review_status": "REVIEWED", "notes": "Audited in integration test."},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["review_status"] == "REVIEWED"

    # 9. Faculty Force-End Session Early
    end_resp = client.post(
        f"/api/v1/exam-sessions/{session_id}/end",
        json={"reason": "FACULTY_TERMINATED"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert end_resp.status_code == 200
    assert end_resp.json()["status"] == "ENDED"

    # 10. Heartbeat Ping after End (Returns ENDED)
    hb_end_resp = client.post(
        "/api/v1/events/heartbeat",
        headers=student_headers,
        json={"exam_session_id": session_id, "student_id": student_id, "status": "MONITORING"},
    )
    assert hb_end_resp.status_code == 200
    assert hb_end_resp.json()["session_status"] == "ENDED"

    # 11. Export Audit Report
    json_export = client.get(f"/api/v1/reports/{session_id}/export?format=json")
    assert json_export.status_code == 200
    assert session_id in json_export.text

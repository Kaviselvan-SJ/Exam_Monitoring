import json
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient

# Add backend/app to sys.path
backend_app_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "app"))
if backend_app_dir not in sys.path:
    sys.path.insert(0, backend_app_dir)

from main import app
from db.session import get_db, SessionLocal
from models.db_models import StaffUser, ExamSessionDB, Student, StudentExamSessionDB, EventDB, LLMReviewDB
from utils.security import hash_password, create_auth_token

client = TestClient(app)


# =====================================================================
# TEST 1: Real-time Blocked App & Website WebSocket Notifications
# =====================================================================

class MockWebSocket:
    """Mock WebSocket for testing broadcast routing and message receipt."""
    def __init__(self):
        self.sent_messages = []

    async def accept(self):
        pass

    async def send_text(self, text: str):
        self.sent_messages.append(json.loads(text))


def test_realtime_blocked_app_and_website_websocket_notifications():
    """Verify WebSocket handshake, broadcast routing, CRITICAL severity, and payload integrity

    for BLOCKED_APPLICATION_DETECTED and BLOCKED_WEBSITE_ACCESS events.
    """
    from routers.websocket import notifier_manager
    import asyncio

    suffix = uuid.uuid4().hex[:6]
    session_code = f"WS_NOTIF_{suffix}"

    # 1. Verify WebSocket Handshake (Connect & Ping/Pong)
    with client.websocket_connect("/api/v1/ws/notifications") as ws:
        ws.send_text("ping")
        pong_data = json.loads(ws.receive_text())
        assert pong_data["type"] == "pong"

    # 2. Create active exam session
    create_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"WS Test Session {suffix}",
            "session_code": session_code,
            "exam_type": "Programming Lab",
            "start_date": "2026-01-01",
            "start_time": "12:00 AM",
            "end_date": "2026-12-31",
            "end_time": "11:59 PM",
            "blocked_applications": ["discord.exe", "telegram.exe"],
            "blocked_websites": ["chatgpt.com", "gemini.google.com"],
        },
    )
    assert create_resp.status_code == 201
    session_id = create_resp.json()["session_id"]

    # 3. Student joins session
    join_resp = client.post(
        "/api/v1/auth/student/login",
        json={
            "session_id": session_code,
            "roll_number": f"23WS_{suffix}",
            "name": f"Student WS {suffix}",
        },
    )
    assert join_resp.status_code == 200
    student_id = join_resp.json()["student_id"]

    # 4. Attach mock WebSocket listeners (Session subscriber, Global listener, Unrelated session)
    ws_session = MockWebSocket()
    ws_global = MockWebSocket()
    ws_other = MockWebSocket()

    asyncio.run(notifier_manager.connect(ws_session, session_id))
    asyncio.run(notifier_manager.connect(ws_global, None))
    asyncio.run(notifier_manager.connect(ws_other, "OTHER_UNRELATED_SESSION"))

    try:
        # 5. Ingest Blocked Application Event
        app_event = {
            "event_id": f"EVT-BLOCKED-APP-{suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "BLOCKED_APPLICATION_DETECTED",
            "source": "process_monitor",
            "data": {
                "process_name": "discord.exe",
                "process_id": 14208,
                "window_title": "Discord #exam-cheat",
                "is_blocked": True,
            },
        }
        ingest_app_resp = client.post("/api/v1/events", json=app_event)
        assert ingest_app_resp.status_code == 201

        # Assert session subscriber received the alert immediately
        assert len(ws_session.sent_messages) == 1
        msg1 = ws_session.sent_messages[-1]
        assert msg1["event_type"] == "BLOCKED_APPLICATION_DETECTED"
        assert msg1["severity"] == "CRITICAL"
        assert msg1["session_id"] == session_id
        assert msg1["student_id"] == student_id
        assert msg1["roll_number"] == f"23WS_{suffix}"
        assert msg1["data"]["process_name"] == "discord.exe"

        # Assert global faculty dashboard listener also received the alert
        assert len(ws_global.sent_messages) == 1
        assert ws_global.sent_messages[-1]["event_type"] == "BLOCKED_APPLICATION_DETECTED"

        # Assert unrelated session listener did NOT receive the alert
        assert len(ws_other.sent_messages) == 0

        # 6. Ingest Blocked Website Event
        web_event = {
            "event_id": f"EVT-BLOCKED-WEB-{suffix}",
            "session_id": session_id,
            "student_id": student_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "BLOCKED_WEBSITE_ACCESS",
            "source": "browser_extension",
            "data": {
                "url": "https://chatgpt.com/c/lab-help",
                "domain": "chatgpt.com",
                "title": "ChatGPT - Lab Assistance",
                "is_blocked": True,
            },
        }
        ingest_web_resp = client.post("/api/v1/events", json=web_event)
        assert ingest_web_resp.status_code == 201

        assert len(ws_session.sent_messages) == 2
        msg2 = ws_session.sent_messages[-1]
        assert msg2["event_type"] == "BLOCKED_WEBSITE_ACCESS"
        assert msg2["severity"] == "CRITICAL"
        assert msg2["data"]["domain"] == "chatgpt.com"

        assert len(ws_global.sent_messages) == 2
        assert len(ws_other.sent_messages) == 0

    finally:
        notifier_manager.disconnect(ws_session)
        notifier_manager.disconnect(ws_global)
        notifier_manager.disconnect(ws_other)


# =====================================================================
# TEST 2: AI-Assisted Behavioral Secondary Assessment
# =====================================================================

def test_ai_assisted_behavioral_assessment_grounding_and_persistence():
    """Verify AI behavioral assessment uses assigned exam question from DB,

    gathers telemetry events, produces structured response, and persists to LLMReviewDB.
    """
    suffix = uuid.uuid4().hex[:6]
    session_code = f"LLM_GROUND_{suffix}"
    assigned_question = (
        f"Problem Statement #{suffix}: Implement a multi-threaded web scraper in Python "
        "using requests and queue, adhering to robots.txt rate limiting."
    )

    # 1. Create session with explicit exam_question
    create_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Concurrency Lab {suffix}",
            "session_code": session_code,
            "exam_type": "Practical Exam",
            "start_date": "2026-01-01",
            "start_time": "12:00 AM",
            "end_date": "2026-12-31",
            "end_time": "11:59 PM",
            "exam_question": assigned_question,
            "blocked_applications": ["discord.exe"],
            "blocked_websites": ["chatgpt.com"],
        },
    )
    assert create_resp.status_code == 201
    session_id = create_resp.json()["session_id"]
    assert create_resp.json()["exam_question"] == assigned_question

    # 2. Student joins
    join_resp = client.post(
        "/api/v1/auth/student/login",
        json={
            "session_id": session_code,
            "roll_number": f"23LLM_{suffix}",
            "name": f"Alice Developer {suffix}",
        },
    )
    assert join_resp.status_code == 200
    student_id = join_resp.json()["student_id"]

    # 3. Stream real telemetry events (process, window, search, clipboard, blocked)
    telemetry = [
        ("PROCESS_STARTED", "windows_agent", {"process_name": "pycharm64.exe", "command_line": "pycharm scraper.py"}),
        ("WINDOW_FOCUS", "windows_agent", {"process_name": "pycharm64.exe", "window_title": "scraper.py - PyCharm"}),
        ("CLIPBOARD_COPY", "windows_agent", {"application": "msedge.exe", "text_length": 180}),
        ("CLIPBOARD_PASTE", "windows_agent", {"application": "pycharm64.exe", "text_length": 180}),
        ("SEARCH_QUERY", "browser_extension", {"search_engine": "Google", "query": "python queue threading worker example"}),
        ("BLOCKED_APPLICATION_DETECTED", "process_monitor", {"process_name": "discord.exe", "is_blocked": True}),
    ]

    for idx, (ev_type, src, data) in enumerate(telemetry):
        client.post(
            "/api/v1/events",
            json={
                "event_id": f"EVT-LLM-{suffix}-{idx}",
                "session_id": session_id,
                "student_id": student_id,
                "timestamp": (datetime.now(timezone.utc) - timedelta(minutes=10 - idx)).isoformat(),
                "event_type": ev_type,
                "source": src,
                "data": data,
            },
        )

    # 4. Trigger LLM review generation
    llm_resp = client.post(f"/api/v1/exam-sessions/{session_id}/students/{student_id}/llm-review")
    assert llm_resp.status_code == 200
    review = llm_resp.json()

    # Verify structured fields
    assert review["session_id"] == session_id
    assert review["exam_question"] == assigned_question
    assert "assessment" in review and len(review["assessment"]) > 20
    assert "observations" in review and isinstance(review["observations"], list)
    assert "alternative_explanations" in review and len(review["alternative_explanations"]) >= 1
    assert "limitations" in review or "uncertainty" in review
    assert "recommended_action" in review
    assert 0.0 <= review["confidence"] <= 1.0
    assert "evidence_summary" in review
    assert review["evidence_summary"]["total_events_analyzed"] >= 6
    assert review["evidence_summary"]["blocked_application_violations"] >= 1

    # 5. Verify persistence in LLMReviewDB via GET endpoint
    get_review_resp = client.get(f"/api/v1/exam-sessions/{session_id}/students/{student_id}/llm-review")
    assert get_review_resp.status_code == 200
    stored_review = get_review_resp.json()
    assert stored_review["assessment"] == review["assessment"]
    assert stored_review["exam_question"] == assigned_question


# =====================================================================
# TEST 3: Staff Authentication, Presence Heartbeat, Logout & Scoping
# =====================================================================

def test_staff_authentication_presence_and_scoped_sessions():
    """Verify staff login with hashed password, online tracking, heartbeat, logout,

    and role-scoped session filtering (staff sees own, admin sees all).
    """
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:6]
    staff_username = f"proctor_{suffix}"
    staff_email = f"proctor_{suffix}@institution.edu"
    raw_password = "SecretProctor99!"

    # 1. Provision staff user directly with PBKDF2 hash
    new_staff = StaffUser(
        staff_id=f"STAFF-{suffix}",
        username=staff_username,
        name=f"Proctor {suffix}",
        email=staff_email,
        hashed_password=hash_password(raw_password),
        role="STAFF",
        department="Information Technology",
        is_active=True,
        is_online=False,
    )
    db.add(new_staff)
    db.commit()
    db.close()

    # 2. Login using username
    login_user_resp = client.post(
        "/api/v1/auth/staff/login",
        json={"email": staff_username, "password": raw_password},
    )
    assert login_user_resp.status_code == 200
    login_data = login_user_resp.json()
    staff_token = login_data["token"]
    assert login_data["username"] == staff_username
    assert login_data["role"] == "STAFF"

    # 3. Verify presence heartbeat
    hb_resp = client.post(
        "/api/v1/auth/staff/heartbeat",
        json={"current_session_name": f"Session_{suffix}"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert hb_resp.status_code == 200
    assert hb_resp.json()["is_online"] is True

    # 4. Create a session belonging specifically to this staff member
    my_sess_code = f"MY_SESS_{suffix}"
    client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"My Specific Session {suffix}",
            "session_code": my_sess_code,
            "exam_type": "Quiz",
            "start_date": "2026-01-01",
            "start_time": "12:00 AM",
            "end_date": "2026-12-31",
            "end_time": "11:59 PM",
        },
        headers={"Authorization": f"Bearer {staff_token}"},
    )

    # 5. Create another session belonging to another faculty
    other_sess_code = f"OTHER_SESS_{suffix}"
    client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Other Faculty Session {suffix}",
            "session_code": other_sess_code,
            "exam_type": "Quiz",
            "start_date": "2026-01-01",
            "start_time": "12:00 AM",
            "end_date": "2026-12-31",
            "end_time": "11:59 PM",
        },
        # Without this staff's token (uses default FACULTY-001)
    )

    # 6. Scoped query: As STAFF, list_exam_sessions should only return sessions created by this staff
    scoped_list_resp = client.get(
        "/api/v1/exam-sessions",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert scoped_list_resp.status_code == 200
    scoped_sessions = scoped_list_resp.json()
    scoped_codes = [s["session_code"] for s in scoped_sessions]
    assert my_sess_code in scoped_codes
    assert other_sess_code not in scoped_codes

    # 7. As ADMIN, list_exam_sessions returns all sessions
    admin_token = create_auth_token({"sub": "admin", "role": "ADMIN", "user_id": "ADMIN-001"})
    admin_list_resp = client.get(
        "/api/v1/exam-sessions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_list_resp.status_code == 200
    admin_codes = [s["session_code"] for s in admin_list_resp.json()]
    assert my_sess_code in admin_codes
    assert other_sess_code in admin_codes

    # 8. Staff Logout
    logout_resp = client.post(
        "/api/v1/auth/staff/logout",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json()["is_online"] is False


# =====================================================================
# TEST 4: Overall Admin Dashboard & Staff Management API
# =====================================================================

def test_admin_dashboard_metrics_and_role_protection():
    """Verify admin dashboard returns comprehensive metrics and enforces ADMIN role."""
    suffix = uuid.uuid4().hex[:6]
    admin_token = create_auth_token({"sub": "admin", "role": "ADMIN", "user_id": "ADMIN-001"})
    staff_token = create_auth_token({"sub": "staff", "role": "STAFF", "user_id": "STAFF-999"})

    # 1. Non-admin access should be rejected with 403 Forbidden
    forbidden_resp = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert forbidden_resp.status_code == 403

    # 2. Admin access succeeds and returns full dashboard response
    admin_resp = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_resp.status_code == 200
    dashboard = admin_resp.json()
    assert "total_staff" in dashboard
    assert "active_staff" in dashboard
    assert "inactive_staff" in dashboard
    assert "currently_logged_in_staff" in dashboard
    assert "active_exam_sessions" in dashboard
    assert "total_students" in dashboard
    assert isinstance(dashboard["staff_members"], list)

    # 3. Provision new staff member via POST /api/v1/admin/staff
    new_username = f"new_proctor_{suffix}"
    create_staff_resp = client.post(
        "/api/v1/admin/staff",
        json={
            "name": f"New Proctor {suffix}",
            "username": new_username,
            "email": f"{new_username}@univ.edu",
            "password": "Password123!",
            "role": "STAFF",
            "department": "Cybersecurity",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_staff_resp.status_code == 201
    created_staff = create_staff_resp.json()
    assert created_staff["username"] == new_username
    created_id = created_staff["staff_id"]

    # 4. Toggle staff status (Deactivate) via PUT /api/v1/admin/staff/{staff_id}
    deact_resp = client.put(
        f"/api/v1/admin/staff/{created_id}",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert deact_resp.status_code == 200
    assert deact_resp.json()["is_active"] is False

    # 5. Verify deactivated staff cannot log in
    deact_login_resp = client.post(
        "/api/v1/auth/staff/login",
        json={"email": new_username, "password": "Password123!"},
    )
    assert deact_login_resp.status_code == 403
    assert "deactivated" in deact_login_resp.json()["detail"].lower()


# =====================================================================
# TEST 5: Rule-Based Risk Engine Verification & Student Isolation
# =====================================================================

def test_rule_based_risk_engine_verification_and_student_isolation():
    """Verify deterministic scoring across indicators and complete student isolation."""
    suffix = uuid.uuid4().hex[:6]
    session_code = f"RULE_ENG_{suffix}"

    # 1. Create exam session
    client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Risk Rule Verification {suffix}",
            "session_code": session_code,
            "exam_type": "Programming Lab",
            "start_date": "2026-01-01",
            "start_time": "12:00 AM",
            "end_date": "2026-12-31",
            "end_time": "11:59 PM",
            "blocked_applications": ["discord.exe"],
            "blocked_websites": ["chegg.com"],
        },
    )

    # 2. Student A (Clean student)
    join_a = client.post(
        "/api/v1/auth/student/login",
        json={"session_id": session_code, "roll_number": f"23CLEAN_{suffix}", "name": "Clean Student"},
    )
    student_a_id = join_a.json()["student_id"]

    # Ingest only benign events for Student A
    client.post(
        "/api/v1/events",
        json={
            "event_id": f"EVT-A1-{suffix}",
            "session_id": session_code,
            "student_id": student_a_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "PROCESS_STARTED",
            "source": "windows_agent",
            "data": {"process_name": "python.exe"},
        },
    )

    # 3. Student B (Violating student)
    join_b = client.post(
        "/api/v1/auth/student/login",
        json={"session_id": session_code, "roll_number": f"23VIOL_{suffix}", "name": "Violating Student"},
    )
    student_b_id = join_b.json()["student_id"]

    # Ingest multiple violation events for Student B
    violation_events = [
        ("BLOCKED_APPLICATION_DETECTED", "process_monitor", {"process_name": "discord.exe", "is_blocked": True}),
        ("BLOCKED_WEBSITE_ACCESS", "browser_extension", {"url": "https://chegg.com/answer", "domain": "chegg.com", "is_blocked": True}),
        ("CLIPBOARD_PASTE", "windows_agent", {"text_length": 500, "application": "Code.exe"}),
    ]
    for idx, (evt, src, data) in enumerate(violation_events):
        client.post(
            "/api/v1/events",
            json={
                "event_id": f"EVT-B{idx}-{suffix}",
                "session_id": session_code,
                "student_id": student_b_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": evt,
                "source": src,
                "data": data,
            },
        )

    # 4. Check Student A analysis: must remain LOW risk
    analysis_a = client.get(f"/api/v1/exam-sessions/{session_code}/students/{student_a_id}/analysis").json()
    assert analysis_a["risk_level"] in ("LOW", "CLEAR")
    assert analysis_a["risk_score"] < 0.4

    # 5. Check Student B analysis: must escalate to HIGH risk with indicators
    analysis_b = client.get(f"/api/v1/exam-sessions/{session_code}/students/{student_b_id}/analysis").json()
    assert analysis_b["risk_level"] == "HIGH"
    assert analysis_b["risk_score"] >= 0.7
    assert len(analysis_b["indicators"]) > 0

    # 6. Verify absolute isolation: Student A has NOT received any violations from Student B
    session_students = client.get(f"/api/v1/exam-sessions/{session_code}/students").json()
    part_a = next(s for s in session_students if s["student_id"] == student_a_id)
    part_b = next(s for s in session_students if s["student_id"] == student_b_id)
    assert part_a["events_count"] == 1
    assert part_b["events_count"] == 3
    assert part_a["risk_level"] in ("LOW", "CLEAR")
    assert part_b["risk_level"] == "HIGH"

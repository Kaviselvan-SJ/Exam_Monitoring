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
from utils.security import hash_password
from online_test_support import staff_headers, join_student, telemetry_headers

@pytest.fixture
def client(online_client):
    online_client.headers.update(staff_headers(online_client))
    return online_client


# =====================================================================
# TEST 1: Real-time Blocked App & Website WebSocket Notifications
# =====================================================================

def test_realtime_blocked_app_and_website_websocket_notifications(client):
    from test_online_security import create_exam

    exam = create_exam(client, client.headers)
    joined = join_student(client, exam, uuid.uuid4().hex)
    student_id = joined.json()["student_id"]
    protocols = ["exam-monitoring", client.headers["Authorization"].split()[1]]
    url = "/api/v1/ws/notifications"

    def send_event(kind, source, data):
        response = client.post("/api/v1/events", headers=telemetry_headers(joined), json={
            "event_id": uuid.uuid4().hex, "session_id": exam, "student_id": student_id,
            "timestamp": datetime.now(timezone.utc).isoformat(), "event_type": kind,
            "source": source, "data": data,
        })
        assert response.status_code == 201

    with client.websocket_connect(f"{url}?session_id={exam}", subprotocols=protocols) as ws:
        assert ws.receive_json()["type"] == "scope"
        assert ws.receive_json()["type"] == "checkpoint"
        ws.send_text("ping")
        assert ws.receive_json()["type"] == "pong"
        send_event("BLOCKED_APPLICATION_DETECTED", "process_monitor", {"application": "discord.exe"})
        alert = ws.receive_json()
        assert alert["event_type"] == "BLOCKED_APPLICATION_DETECTED"
        assert alert["severity"] == "CRITICAL"
        assert alert["student_id"] == student_id

    send_event("BLOCKED_WEBSITE_ACCESS", "browser_extension", {"domain": "example.org"})
    with client.websocket_connect(f"{url}?after={alert['cursor']}", subprotocols=protocols) as ws:
        assert ws.receive_json()["type"] == "scope"
        replayed = ws.receive_json()
        assert replayed["event_type"] == "BLOCKED_WEBSITE_ACCESS"
        assert replayed["data"]["domain"] == "example.org"
        assert int(replayed["cursor"]) > int(alert["cursor"])


# =====================================================================
# TEST 2: AI-Assisted Behavioral Secondary Assessment
# =====================================================================

def test_ai_assisted_behavioral_assessment_grounding_and_persistence(client):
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
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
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
    join_resp = join_student(client, session_code, f"23LLM_{suffix}", f"Alice Developer {suffix}")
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
            headers=telemetry_headers(join_resp),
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
    assert review["confidence"] is None
    assert review["provenance"]["provider"] == "local_rules"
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

def test_staff_authentication_presence_and_scoped_sessions(client):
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
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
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
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
            "end_time": "11:59 PM",
        },
        # The fixture client belongs to another staff member.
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
    admin_token = staff_headers(client, role="ADMIN")["Authorization"].split()[1]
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

def test_admin_dashboard_metrics_and_role_protection(client):
    """Verify admin dashboard returns comprehensive metrics and enforces ADMIN role."""
    suffix = uuid.uuid4().hex[:6]
    admin_token = staff_headers(client, role="ADMIN")["Authorization"].split()[1]
    staff_token = staff_headers(client)["Authorization"].split()[1]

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

def test_rule_based_risk_engine_verification_and_student_isolation(client):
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
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
            "end_time": "11:59 PM",
            "blocked_applications": ["discord.exe"],
            "blocked_websites": ["chegg.com"],
        },
    )

    # 2. Student A (Clean student)
    join_a = join_student(client, session_code, f"23CLEAN_{suffix}", "Clean Student")
    student_a_id = join_a.json()["student_id"]

    # Ingest only benign events for Student A
    client.post(
        "/api/v1/events",
        headers=telemetry_headers(join_a),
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
    join_b = join_student(client, session_code, f"23VIOL_{suffix}", "Violating Student")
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
            headers=telemetry_headers(join_b),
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


# =====================================================================
# TEST 6: Event Ingestion Idempotency & Duplicate Prevention
# =====================================================================

def test_event_ingestion_idempotency_duplicate_handling(client):
    """Verify duplicate event submissions are handled idempotently without throwing 500 error."""
    suffix = uuid.uuid4().hex[:6]
    session_code = f"IDEM_{suffix}"
    event_id = f"EVT-IDEM-{suffix}"

    # 1. Create exam session
    create_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Idempotency Session {suffix}",
            "session_code": session_code,
            "exam_type": "Programming Lab",
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
            "end_time": "11:59 PM",
        },
    )
    assert create_resp.status_code == 201

    payload = {
        "event_id": event_id,
        "session_id": session_code,
        "student_id": f"23IDEM_{suffix}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": "PROCESS_STARTED",
        "source": "windows_agent",
        "data": {"process_name": "python.exe"},
    }

    joined = join_student(client, session_code, payload["student_id"])
    # 2. First submission -> status: success, code: 201
    resp1 = client.post("/api/v1/events", json=payload, headers=telemetry_headers(joined))
    assert resp1.status_code == 201
    assert resp1.json()["status"] == "success"
    assert resp1.json()["event_id"] == event_id

    # 3. Duplicate submission -> handled idempotently, code: 201, status: duplicate (no 500 IntegrityError)
    resp2 = client.post("/api/v1/events", json=payload, headers=telemetry_headers(joined))
    assert resp2.status_code == 201
    assert resp2.json()["status"] == "duplicate"
    assert resp2.json()["event_id"] == event_id


# =====================================================================
# TEST 7: AI Assessment with Custom Question & Mock LLM Provider
# =====================================================================

def test_ai_assessment_custom_question_and_mock_provider(client, monkeypatch):
    """Verify AI assessment accepts custom question in request body and works with mock provider."""
    suffix = uuid.uuid4().hex[:6]
    session_code = f"MOCK_LLM_{suffix}"

    # 1. Create session without question
    create_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Mock LLM Session {suffix}",
            "session_code": session_code,
            "exam_type": "Programming Lab",
            "start_date": "2020-01-01",
            "start_time": "12:00 AM",
            "end_date": "2098-12-31",
            "end_time": "11:59 PM",
        },
    )
    assert create_resp.status_code == 201
    session_id = create_resp.json()["session_id"]

    # 2. Student joins
    join_resp = join_student(client, session_code, f"23LLM_{suffix}", f"Student Mock {suffix}")
    assert join_resp.status_code == 200
    student_id = join_resp.json()["student_id"]

    assert client.post("/api/v1/events", headers=telemetry_headers(join_resp), json={
        "event_id": f"MOCK-OBS-{suffix}", "session_id": session_id, "student_id": student_id,
        "timestamp": datetime.now(timezone.utc).isoformat(), "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor", "data": {"process_name": "editor.exe"},
    }).status_code == 201
    # 3. Exercise the external provider adapter with a stub HTTP response.
    import io

    custom_question = "Implement Dijkstra's shortest path algorithm using a min-heap in Python."
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setenv("ALLOW_EXTERNAL_AI_REVIEW", "true")

    def mock_response(request, timeout):
        provider_input = json.loads(request.data)["contents"][0]["parts"][0]["text"]
        assert custom_question in provider_input
        assert f"MOCK-OBS-{suffix}" in provider_input
        assert f"Student Mock {suffix}" not in provider_input
        assert "editor.exe" not in provider_input
        result = json.dumps({"assessment": "Deterministic simulated assessment", "confidence": 0.99})
        return io.BytesIO(json.dumps({"modelVersion": "test-model-001", "candidates": [
            {"content": {"parts": [{"text": result}]}}
        ]}).encode())

    monkeypatch.setattr("services.llm_service.urllib.request.urlopen", mock_response)
    url = f"/api/v1/exam-sessions/{session_id}/students/{student_id}/llm-review"
    review_resp = client.post(url, json={"exam_question": custom_question})
    assert review_resp.status_code == 200
    data = review_resp.json()
    assert data["exam_question"] == custom_question
    assert data["assessment"] == "Deterministic simulated assessment"
    assert data["confidence"] == 0.99
    assert data["provenance"]["provider"] == "gemini"
    assert data["provenance"]["model"] == "test-model-001"

    stored = client.get(url).json()
    assert stored["exam_question"] == custom_question
    assert stored["assessment"] == data["assessment"]




# =====================================================================
# TEST 9: Exam Session Lifecycle Boundary Validations
# =====================================================================

def test_exam_session_validation_boundary_conditions(client):
    """Verify session creation rejects end time before start time, and student cannot join concluded or upcoming sessions."""
    suffix = uuid.uuid4().hex[:6]

    # End time before start time must return 400
    invalid_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Invalid Window {suffix}",
            "session_code": f"INV_{suffix}",
            "exam_type": "Lab",
            "start_date": "2026-08-20",
            "start_time": "10:00 AM",
            "end_date": "2026-08-20",
            "end_time": "09:00 AM",  # Earlier than start!
            "timezone": "Asia/Kolkata",
        },
    )
    assert invalid_resp.status_code == 400
    assert "end time must be after start time" in invalid_resp.json()["detail"].lower()

    # Session in future (Upcoming)
    future_code = f"FUT_{suffix}"
    fut_resp = client.post(
        "/api/v1/exam-sessions",
        json={
            "session_name": f"Future Exam {suffix}",
            "session_code": future_code,
            "exam_type": "Lab",
            "start_date": "2099-01-01",
            "start_time": "10:00 AM",
            "end_date": "2099-01-01",
            "end_time": "12:00 PM",
            "timezone": "Asia/Kolkata",
        },
    )
    assert fut_resp.status_code == 201

    # Student cannot join upcoming session
    fut_join = client.post(
        "/api/v1/auth/student/login",
        json={"session_id": future_code, "roll_number": f"23FUT_{suffix}", "name": "Early Student"},
    )
    assert fut_join.status_code == 400
    assert "not started yet" in fut_join.json()["detail"].lower()

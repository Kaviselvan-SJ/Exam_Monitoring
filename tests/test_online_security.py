from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from starlette.websockets import WebSocketDisconnect

from db.session import SessionLocal
from models.db_models import AuditLogDB, EventDB
from online_test_support import assign_student, join_student, staff_headers, telemetry_headers


def create_exam(client, owner, lab_id=None, **policy):
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    start, end = now - timedelta(minutes=10), now + timedelta(hours=1)
    response = client.post("/api/v1/exam-sessions", headers=owner, json={
        "lab_id": lab_id, "session_name": "Security integration", **policy, "session_code": uuid4().hex,
        "exam_type": "Practical", "start_date": start.date().isoformat(),
        "start_time": start.strftime("%H:%M"), "end_date": end.date().isoformat(),
        "end_time": end.strftime("%H:%M"), "blocked_websites": ["example.org"],
    })
    assert response.status_code == 201, response.text
    return response.json()["session_id"]


@pytest.mark.parametrize(("role", "other_portal"), [("ADMIN", "STAFF"), ("STAFF", "ADMIN")])
def test_staff_sign_in_portals_enforce_roles(online_client, role, other_portal):
    email = f"{uuid4().hex}@test.invalid"
    existing = staff_headers(online_client, role=role, email=email)
    login = "/api/v1/auth/staff/login"
    credentials = {"username_or_email": email, "password": "Test staff password!"}
    denied = online_client.post(login, json={**credentials, "portal": other_portal})
    assert denied.status_code == 403
    assert "token" not in denied.json()
    assert online_client.get("/api/v1/auth/staff/me", headers=existing).status_code == 200

    accepted = online_client.post(login, json={**credentials, "portal": role})
    assert accepted.status_code == 200
    assert accepted.json()["role"] == role


def test_staff_provisioning_is_reflected_in_admin_dashboard(online_client):
    admin = staff_headers(online_client, role="ADMIN")
    username = uuid4().hex
    created = online_client.post("/api/v1/admin/staff", headers=admin, json={
        "name": "Examiner", "username": username, "email": f"{username}@test.invalid",
        "password": "Test staff password!", "department": "Mathematics",
    })
    assert created.status_code == 201
    assert created.json()["department"] == "Mathematics"
    dashboard = online_client.get("/api/v1/admin/dashboard", headers=admin).json()
    staff = next(row for row in dashboard["staff_members"] if row["username"] == username)
    assert staff["department"] == "Mathematics"
    activity = next(row for row in dashboard["recent_activity"] if row["details"].get("username") == username)
    assert activity["action"] == "STAFF_ACCOUNT_CREATED"
    assert activity["actor_name"] == "Test examiner"


def test_staff_scope_and_revocation(online_client):
    client = online_client
    assert client.get("/api/v1/exam-sessions").status_code == 401
    assert client.post("/api/v1/auth/staff/login", json={
        "email": "admin@institution.edu", "password": "Unknown admin credential",
    }).status_code == 401
    owner, stranger = staff_headers(client), staff_headers(client)
    exam = create_exam(client, owner)
    base = f"/api/v1/exam-sessions/{exam}"
    for route in (base, base + "/students", f"/api/v1/reports/{exam}/export"):
        assert client.get(route, headers=stranger).status_code == 404
    assert client.post(base + "/end", headers=stranger, json={}).status_code == 404
    assert client.delete(base, headers=stranger).status_code == 404
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/ws/notifications"):
            pass
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/v1/ws/notifications?session_id={exam}",
                                      subprotocols=["exam-monitoring", stranger["Authorization"].split()[1]]):
            pass
    admin = staff_headers(client, role="ADMIN")
    staff = client.get("/api/v1/admin/staff", headers=admin).json()
    owner_id = next(row["created_by_faculty_id"] for row in
                    client.get("/api/v1/exam-sessions", headers=owner).json())
    assert any(row["staff_id"] == owner_id for row in staff)
    assert client.post("/api/v1/auth/staff/logout", headers=owner).status_code == 200
    assert client.get(base, headers=owner).status_code == 401


def test_participation_privacy_export_and_delete(online_client):
    client = online_client
    owner = staff_headers(client)
    exam, unrelated_exam = create_exam(client, owner), create_exam(client, owner)
    roll = uuid4().hex
    student_id = assign_student(exam, roll, "Candidate", "Test student password!")
    credentials = {"session_id": exam, "roll_number": roll, "name": "Candidate", "password": "wrong"}
    assert client.post("/api/v1/auth/student/login", json=credentials).status_code == 400
    credentials.update(session_id=unrelated_exam, password="Test student password!")
    assert client.post("/api/v1/auth/student/login", json=credentials).status_code == 400
    joined = join_student(client, exam, roll)
    student = telemetry_headers(joined)
    context = client.get("/api/v1/events/context", headers=student)
    assert context.status_code == 200
    assert context.json()["blocked_websites"] == ["example.org"]
    assert client.get("/api/v1/exam-sessions", headers=student).status_code == 401

    payload = {
        "event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
        "student_id": student_id, "session_id": exam, "event_type": "CLIPBOARD_COPY",
        "source": "clipboard_monitor",
        "data": {"content_type": "unicode_text", "content_length": 12, "text_content": "private text"},
    }
    assert client.post("/api/v1/events", json=payload).status_code == 401
    assert client.post("/api/v1/events", headers=student,
                       json={**payload, "session_id": unrelated_exam}).status_code == 403
    assert client.post("/api/v1/events", headers=student,
                       json={**payload, "student_id": "other"}).status_code == 403
    assert client.post("/api/v1/events", headers=student,
                       json={**payload, "timestamp": "2026-01-01T00:00:00"}).status_code == 422
    assert client.post("/api/v1/events", headers=student, json=payload).status_code == 201
    assert client.post("/api/v1/events", headers=student, json={
        **payload, "event_id": uuid4().hex, "event_type": "STUDENT_SUBMITTED", "data": {},
    }).status_code == 201
    with SessionLocal() as db:
        stored = db.get(EventDB, payload["event_id"])
        assert stored.monitoring_session_id == joined.json()["monitoring_session_id"]
        assert stored.data == {"content_type": "unicode_text", "content_length": 12}

    base = f"/api/v1/exam-sessions/{exam}"
    export = f"/api/v1/reports/{exam}/students/{student_id}/export"
    assert client.get(export, headers=owner).status_code == 409
    assert client.delete(base, headers=owner).status_code == 409
    assert client.post(base + "/end", headers=owner, json={"reason": "Finished"}).status_code == 200
    assert client.post("/api/v1/events", headers=student,
                       json={**payload, "event_id": uuid4().hex}).status_code == 409
    result = client.get(export, headers=owner)
    assert result.status_code == 200
    assert "attachment" in result.headers["Content-Disposition"]
    record = result.json()
    assert "risk_score" in record["analysis"]
    assert record["evidence"][0]["timestamp"] == payload["timestamp"]
    assert "private text" not in result.text
    assert client.delete(base, headers=owner).status_code == 200
    assert client.get(export, headers=owner).status_code == 404
    with SessionLocal() as db:
        assert db.get(EventDB, payload["event_id"]) is None
        assert db.query(AuditLogDB).filter_by(exam_session_id=exam, action="EXAM_DATA_DELETED").count() == 1

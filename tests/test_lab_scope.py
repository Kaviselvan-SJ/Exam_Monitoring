from datetime import datetime, timezone
from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from db.session import SessionLocal
from models.db_models import Institution
from online_test_support import assign_student, staff_headers, telemetry_headers
from routers.websocket import poll_subscription
from test_online_security import create_exam


def test_separate_institutions_and_shared_lab(online_client):
    client = online_client
    a, b = uuid4().hex, uuid4().hex
    with SessionLocal() as db:
        db.add_all([Institution(institution_id=a, name="North"), Institution(institution_id=b, name="South")])
        db.commit()

    admin = staff_headers(client, role="ADMIN", institution_id=a)
    outsider = staff_headers(client, role="ADMIN", institution_id=b)
    teacher = staff_headers(client, institution_id=a)
    co_proctor = staff_headers(client, institution_id=a)

    def staff_id(headers):
        return client.get("/api/v1/auth/staff/me", headers=headers).json()["user_id"]

    def create_lab(headers, name):
        response = client.post("/api/v1/labs", headers=headers, json={"name": name})
        assert response.status_code == 201, response.text
        return response.json()["lab_id"]

    lab_a = create_lab(admin, "Programming")
    lab_b = create_lab(outsider, "Programming")
    off_limits = create_lab(admin, "Networks")
    assignment = f"/api/v1/labs/{lab_a}/staff"
    assert client.put(f"{assignment}/{staff_id(outsider)}", headers=admin).status_code == 404
    assert client.put(f"{assignment}/{staff_id(teacher)}", headers=teacher).status_code == 403
    for actor in (teacher, co_proctor):
        for _ in range(2):
            assert client.put(f"{assignment}/{staff_id(actor)}", headers=admin).status_code == 200
    labs = client.get("/api/v1/labs", headers=teacher).json()
    assert [entry["lab_id"] for entry in labs["labs"]] == [lab_a]
    assert len(client.get("/api/v1/labs", headers=admin).json()["labs"]) == 2

    shared = create_exam(client, teacher, lab_a)
    other_lab = create_exam(client, admin, off_limits)
    other_tenant = create_exam(client, outsider, lab_b)
    response = client.get(f"/api/v1/exam-sessions/{shared}", headers=co_proctor)
    assert response.status_code == 200
    assert response.json()["lab_name"] == "Programming"
    for foreign in (other_lab, other_tenant):
        assert client.get(f"/api/v1/exam-sessions/{foreign}", headers=teacher).status_code == 404
        assert client.get(f"/api/v1/reports/{foreign}/export", headers=teacher).status_code == 404
    assert client.get(f"/api/v1/exam-sessions/{shared}", headers=outsider).status_code == 404
    assert client.get("/api/v1/sessions", headers=outsider).status_code == 404
    assert client.put(f"/api/v1/admin/staff/{staff_id(teacher)}", headers=outsider, json={"is_active": False}).status_code == 404
    visible = client.get("/api/v1/exam-sessions", headers=teacher, params={"lab_id": lab_a, "limit": 1, "search": "Security"}).json()
    assert [row["session_id"] for row in visible] == [shared]
    assert client.get("/api/v1/exam-sessions", headers=teacher, params={"lab_id": lab_b}).json() == []
    assert not client.get("/api/v1/exam-sessions", headers=teacher, params={"offset": 1, "limit": 1}).json()

    roll = "ROLL-SHARED"
    first = assign_student(shared, roll, "North student", "North password!")
    second = assign_student(other_tenant, roll, "South student", "South password!")
    assert first != second
    assert client.post(f"/api/v1/exam-sessions/{shared}/students", headers=co_proctor,
                       json={"roll_number": roll}).json()["student_id"] == first
    login = "/api/v1/auth/student/login"
    wrong = {"session_id": other_tenant, "roll_number": roll, "password": "North password!", "name": "North student"}
    assert client.post(login, json=wrong).status_code == 400
    joined = client.post(login, json={**wrong, "session_id": shared})
    assert joined.json()["student_id"] == first
    auth = telemetry_headers(joined)
    assert client.post("/api/v1/events", headers=auth, json={
        "event_id": uuid4().hex, "session_id": shared, "student_id": first,
        "timestamp": datetime.now(timezone.utc).isoformat(), "event_type": "BLOCKED_APPLICATION_DETECTED",
        "source": "process_monitor", "data": {"application": "blocked.exe"},
    }).status_code == 201

    same_time = datetime.now(timezone.utc).isoformat()
    for suffix in ("01", "02"):
        assert client.post("/api/v1/events", headers=auth, json={
            "event_id": shared + suffix, "session_id": shared, "student_id": first,
            "timestamp": same_time, "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor", "data": {"process_name": "editor.exe"},
        }).status_code == 201
    timeline = f"/api/v1/exam-sessions/{shared}/students/{first}/timeline"
    initial = client.get(timeline, headers=co_proctor, params={"category": "WINDOW", "limit": 1}).json()
    assert [event["event_id"] for event in initial] == [shared + "01"]
    continuation = client.get(timeline, headers=co_proctor, params={
        "category": "WINDOW", "limit": 1, "after_time": initial[0]["timestamp"], "after_event": initial[0]["event_id"],
    }).json()
    assert [event["event_id"] for event in continuation] == [shared + "02"]
    assert client.get(timeline, headers=co_proctor, params={"event": shared + "02"}).json() == continuation
    latest = client.get(timeline, headers=co_proctor, params={"order": "desc", "category": "WINDOW", "limit": 1}).json()
    assert latest == continuation
    next_older = client.get(timeline, headers=co_proctor, params={
        "order": "desc", "category": "WINDOW", "limit": 1,
        "after_time": latest[0]["timestamp"], "after_event": latest[0]["event_id"],
    }).json()
    assert next_older == initial


    token = co_proctor["Authorization"].split()[1]
    _, cursor, events = poll_subscription(token, None, 0)
    assert [event["session_id"] for event in events] == [shared]
    assert cursor > 0
    assert poll_subscription(outsider["Authorization"].split()[1], None, 0)[2] == []
    csv = client.get(f"/api/v1/reports/{shared}/export?format=csv", headers=co_proctor)
    assert csv.status_code == 200 and "BLOCKED_APPLICATION_DETECTED" in csv.text
    assert second not in csv.text

    assert client.delete(f"{assignment}/{staff_id(co_proctor)}", headers=admin).status_code == 200
    assert client.get(f"/api/v1/exam-sessions/{shared}", headers=co_proctor).status_code == 404
    assert poll_subscription(token, None, 0)[2] == []
    assert poll_subscription(token, shared, 0) is None
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/v1/ws/notifications?session_id={shared}",
                                      subprotocols=["exam-monitoring", token]):
            pass

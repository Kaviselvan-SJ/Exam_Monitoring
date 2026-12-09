from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from db.session import SessionLocal
from models.db_models import AuditLogDB, ExamSessionDB, StudentExamSessionDB
from online_test_support import join_student, staff_headers, telemetry_headers
from test_online_security import create_exam


SENSORS = ["process_monitor", "window_monitor", "clipboard_monitor", "file_monitor"]


def test_offline_capture_recovers_after_submission_and_force_end(online_client):
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    joined = join_student(client, exam, uuid4().hex)
    live = telemetry_headers(joined)
    admission = joined.json()
    browser_context = client.get("/api/v1/events/context", headers=live).json()
    desktop = {"Authorization": "Bearer " + admission["capture_upload_token"]}
    browser = {"Authorization": "Bearer " + browser_context["capture_upload_token"]}
    endpoint = "/api/v1/events/capture"
    observed = datetime.now(timezone.utc).isoformat()
    evidence = {"event_id": uuid4().hex, "session_id": exam, "student_id": admission["student_id"],
                "timestamp": observed, "source": "browser_extension", "event_type": "BLOCKED_WEBSITE_ACCESS",
                "data": {"domain": "example.org"}}
    submission = {**evidence, "event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
                  "source": "student_client_gui", "event_type": "STUDENT_SUBMITTED", "data": {}}

    assert client.post(f"/api/v1/exam-sessions/{exam}/end", headers=owner, json={"reason": "Recovered"}).status_code == 200
    assert client.post(endpoint, headers=live, json=evidence).status_code == 401
    assert client.post(endpoint, headers=browser, json=submission).status_code == 403
    assert client.post("/api/v1/events", headers=browser, json=evidence).status_code == 401
    assert client.post(endpoint, headers=desktop, json=submission).status_code == 201
    for status in ("success", "duplicate"):
        response = client.post(endpoint, headers=browser, json=evidence)
        assert response.status_code == 201, response.text
        assert response.json()["status"] == status
    assert client.post(endpoint, headers=browser, json={
        **evidence, "event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
    }).status_code == 409
    assert client.post(endpoint, headers=browser, json={
        **evidence, "event_id": uuid4().hex, "timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
    }).status_code == 409

    protocols = ["exam-monitoring", owner["Authorization"].split()[1]]
    with client.websocket_connect(f"/api/v1/ws/notifications?session_id={exam}&after=0", subprotocols=protocols) as ws:
        assert ws.receive_json()["type"] == "scope"
        alerts = []
        message = ws.receive_json()
        while message.get("type") != "checkpoint":
            alerts.append(message)
            message = ws.receive_json()
        assert message["caught_up"] is True
        assert [item["event_id"] for item in alerts if item["event_type"] == "BLOCKED_WEBSITE_ACCESS"] == [evidence["event_id"]]


def test_capture_health_submission_and_shutdown(online_client):
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    joined = join_student(client, exam, uuid4().hex)
    student = telemetry_headers(joined)
    subject = joined.json()
    proof = {"exam_session_id": exam, "student_id": subject["student_id"],
             "monitoring_session_id": subject["monitoring_session_id"]}
    roster_path = f"/api/v1/exam-sessions/{exam}/students"

    def heartbeat(**health):
        result = client.post("/api/v1/events/heartbeat", headers=student, json={**proof, **health})
        assert result.status_code == 200, result.text
        return result.json()

    def status():
        return client.get(roster_path, headers=owner).json()[0]["monitoring_status"]

    assert status() == "LOGGED_IN"
    assert heartbeat(source="browser")["message"] == "LOGGED_IN"
    assert heartbeat(ready_sensors=SENSORS[:-1])["message"] == "DEGRADED"
    assert heartbeat(ready_sensors=SENSORS)["message"] == "MONITORING"
    assert heartbeat(source="browser", lost_events=2)["message"] == "DEGRADED"
    assert heartbeat(ready_sensors=SENSORS)["message"] == "DEGRADED"
    with SessionLocal() as db:
        row = db.query(StudentExamSessionDB).filter_by(exam_session_id=exam).one()
        row.last_heartbeat = datetime.now(timezone.utc) - timedelta(minutes=2)
        db.commit()
    assert status() == "DISCONNECTED"
    assert heartbeat(ready_sensors=SENSORS)["message"] == "DEGRADED"

    command = {"event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat()}
    for expected in ("success", "duplicate"):
        response = client.post("/api/v1/events/submit", headers=student, json=command)
        assert response.status_code == 200, response.text
        assert response.json()["status"] == expected
    assert status() == "SUBMITTED"
    assert heartbeat(ready_sensors=SENSORS)["message"] == "SUBMITTED"
    assert client.post("/api/v1/events/submit", headers=student,
                       json={**command, "event_id": uuid4().hex}).status_code == 409

    base = f"/api/v1/exam-sessions/{exam}"
    ends = [client.post(base + "/end", headers=owner, json={"reason": "Finished"}).json() for _ in range(2)]
    assert ends[0]["actual_end_time"] == ends[1]["actual_end_time"]
    with SessionLocal() as db:
        assert db.query(AuditLogDB).filter_by(exam_session_id=exam, action="FACULTY_TERMINATED_SESSION").count() == 1
    assert heartbeat()["session_status"] == "ENDED"
    assert client.post("/api/v1/events/submit", headers=student, json=command).json()["status"] == "duplicate"


def test_scheduled_status_filters_by_server_clock(online_client):
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    with SessionLocal() as db:
        record = db.get(ExamSessionDB, exam)
        record.status = "UPCOMING"
        db.commit()
    active = client.get("/api/v1/exam-sessions?status=ACTIVE", headers=owner).json()
    assert [row["session_id"] for row in active] == [exam]
    with SessionLocal() as db:
        record = db.get(ExamSessionDB, exam)
        record.end_time = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    ended = client.get("/api/v1/exam-sessions?status=ENDED", headers=owner).json()
    assert [row["session_id"] for row in ended] == [exam]


def test_legacy_session_round_trip(online_client):
    client = online_client
    admin = staff_headers(client, role="ADMIN")
    started = client.post("/api/v1/sessions/start", headers=admin, json={
        "student_id": "archive-candidate", "exam_id": "legacy-exam",
    })
    assert started.status_code == 201, started.text
    session_id = started.json()["session_id"]
    loaded = client.get(f"/api/v1/sessions/{session_id}", headers=admin)
    assert loaded.json()["student_id"] == "archive-candidate"
    assert client.post("/api/v1/sessions/end", headers=admin,
                       json={"session_id": session_id}).json()["status"] == "ENDED"



def test_simultaneous_retries_acknowledge_one_event(online_client):
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    joined = join_student(client, exam, uuid4().hex)
    credentials = telemetry_headers(joined)
    event = {
        "event_id": uuid4().hex, "session_id": exam, "student_id": joined.json()["student_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(), "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor", "data": {"process_name": "editor.exe"},
    }

    def send(_):
        response = client.post("/api/v1/events", headers=credentials, json=event)
        assert response.status_code == 201, response.text
        return response.json()["status"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(send, range(4)))
    assert states.count("success") == 1
    assert states.count("duplicate") == 3
    assert client.post("/api/v1/events", headers=credentials, json={
        **event, "data": {"process_name": "different.exe"},
    }).status_code == 409
    roster = client.get(f"/api/v1/exam-sessions/{exam}/students", headers=owner).json()
    assert roster[0]["events_count"] == 1



def test_heartbeat_coalesces_only_unchanged_health(online_client):
    from db.session import SessionLocal
    from models.db_models import StudentExamSessionDB

    client = online_client
    staff = staff_headers(client)
    exam = create_exam(client, staff)
    joined = join_student(client, exam, uuid4().hex)
    student = joined.json()["student_id"]
    headers = telemetry_headers(joined)
    request = {"exam_session_id": exam, "student_id": student, "ready_sensors": SENSORS}

    def last_contact():
        with SessionLocal() as db:
            return db.query(StudentExamSessionDB).filter_by(exam_session_id=exam, student_id=student).one()

    route = "/api/v1/events/heartbeat"
    response = client.post(route, headers=headers, json=request)
    assert response.status_code == 200
    first = last_contact()
    assert client.post(route, headers=headers, json=request).status_code == 200
    assert last_contact().last_heartbeat == first.last_heartbeat

    response = client.post(route, headers=headers, json={**request, "lost_events": 2})
    assert response.status_code == 200
    updated = last_contact()
    assert updated.last_heartbeat > first.last_heartbeat
    assert updated.capture_health["desktop"]["lost_events"] == 2
    assert client.post(f"/api/v1/exam-sessions/{exam}/end", headers=staff, json={}).status_code == 200
    assert client.post(route, headers=headers, json=request).json()["session_status"] == "ENDED"

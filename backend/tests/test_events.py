from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from online_test_support import join_student, telemetry_headers
import uuid


def test_event_ingestion_and_retrieval(test_client):
    uid = uuid.uuid4().hex[:6]
    session_code = f"INGEST_CODE_{uid}"
    event_id = f"EVT-TEST-{uid}"

    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    start, end = now - timedelta(minutes=5), now + timedelta(minutes=30)
    # 1. Create Exam Session
    create_payload = {
        "session_name": "Python Ingestion Exam",
        "session_code": session_code,
        "exam_type": "Lab",
        "start_date": start.date().isoformat(),
        "start_time": start.strftime("%H:%M"),
        "end_date": end.date().isoformat(),
        "end_time": end.strftime("%H:%M"),
        "timezone": "Asia/Kolkata",
    }
    res_create = test_client.post("/api/v1/exam-sessions", json=create_payload)
    assert res_create.status_code == 201
    session_id = res_create.json()["session_id"]

    joined = join_student(test_client, session_id, f"ROLL-{uid}")
    student_id = joined.json()["student_id"]
    # 2. Ingest Valid Telemetry Event
    event_payload = {
        "event_id": event_id,
        "timestamp": "2026-08-20T21:30:00.000000+00:00",
        "student_id": student_id,
        "session_id": session_id,
        "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor",
        "data": {"window_title": "PyCharm Professional", "process_name": "pycharm64.exe"},
    }

    res_ingest = test_client.post("/api/v1/events", json=event_payload, headers=telemetry_headers(joined))
    assert res_ingest.status_code == 201
    assert res_ingest.json()["status"] == "success"
    assert res_ingest.json()["event_id"] == event_id

    # 3. Retrieve Session Student Timeline Events
    res_events = test_client.get(f"/api/v1/exam-sessions/{session_id}/students/{student_id}/timeline")
    assert res_events.status_code == 200
    events_list = res_events.json()
    assert len(events_list) == 1
    assert events_list[0]["event_id"] == event_id
    assert events_list[0]["data"]["window_title"] == "PyCharm Professional"


def test_ingest_event_invalid_schema(test_client):
    invalid_payload = {
        "event_id": f"EVT-BAD-{uuid.uuid4().hex[:6]}",
        "timestamp": "INVALID_TIMESTAMP_FORMAT",
        "student_id": "STU",
        "session_id": "SES-123",
        "event_type": "INVALID_EVENT_TYPE",
        "source": "test",
        "data": {},
    }
    res = test_client.post("/api/v1/events", json=invalid_payload)
    assert res.status_code == 401


def test_ingest_event_nonexistent_session(test_client):
    event_payload = {
        "event_id": f"EVT-TEST-NONEXIST-{uuid.uuid4().hex[:6]}",
        "timestamp": "2026-08-20T21:30:00.000000+00:00",
        "student_id": "STUDENT-200",
        "session_id": "SES-NONEXISTENT",
        "event_type": "PROCESS_START",
        "source": "process_monitor",
        "data": {"process_name": "cmd.exe"},
    }
    res = test_client.post("/api/v1/events", json=event_payload)
    assert res.status_code == 401



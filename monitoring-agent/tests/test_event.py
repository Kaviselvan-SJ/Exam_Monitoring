import json
import pytest
from pydantic import ValidationError
from models.event import TelemetryEvent, EventType


def test_event_instantiation_defaults():
    event = TelemetryEvent(
        student_id="STU-123",
        session_id="SES-456",
        event_type=EventType.PROCESS_START,
        source="test_source",
        data={"process_name": "python.exe", "pid": 9999},
    )

    assert event.event_id.startswith("EVT-")
    assert event.student_id == "STU-123"
    assert event.session_id == "SES-456"
    assert event.event_type == EventType.PROCESS_START
    assert event.source == "test_source"
    assert event.data["process_name"] == "python.exe"
    assert event.data["pid"] == 9999
    assert isinstance(event.timestamp, str)


def test_event_json_serialization():
    event = TelemetryEvent(
        student_id="STU-123",
        session_id="SES-456",
        event_type=EventType.FILE_CREATE,
        source="file_monitor",
        data={"filename": "solution.py", "extension": ".py", "relative_path": "src/solution.py"},
    )

    json_str = event.to_json()
    parsed = json.loads(json_str)

    assert parsed["event_id"] == event.event_id
    assert parsed["student_id"] == "STU-123"
    assert parsed["session_id"] == "SES-456"
    assert parsed["event_type"] == "FILE_CREATE"
    assert parsed["source"] == "file_monitor"
    assert parsed["data"]["filename"] == "solution.py"


def test_event_deserialization():
    raw_data = {
        "event_id": "EVT-001",
        "timestamp": "2026-08-20T21:00:00+00:00",
        "student_id": "STU-99",
        "session_id": "SES-99",
        "event_type": "CLIPBOARD_COPY",
        "source": "clipboard_monitor",
        "data": {"content_type": "text", "content_length": 42},
    }

    event = TelemetryEvent(**raw_data)
    assert event.event_id == "EVT-001"
    assert event.event_type == EventType.CLIPBOARD_COPY
    assert event.data["content_length"] == 42


def test_event_invalid_type():
    with pytest.raises(ValidationError):
        TelemetryEvent(
            student_id="STU-1",
            session_id="SES-1",
            event_type="INVALID_EVENT_TYPE",
            source="test",
            data={},
        )

import pytest
from core.event_validator import EventValidator
from models.event import TelemetryEvent, EventType


def test_validator_valid_telemetry_event():
    validator = EventValidator()
    event = TelemetryEvent(
        student_id="STU-001",
        session_id="SES-001",
        event_type=EventType.PROCESS_START,
        source="process_monitor",
        data={"process_name": "chrome.exe", "pid": 1234},
    )

    result = validator.validate(event)
    assert result.is_valid is True
    assert result.event is not None
    assert result.event.event_id == event.event_id
    assert len(result.errors) == 0


def test_validator_valid_dict_event():
    validator = EventValidator()
    valid_dict = {
        "event_id": "EVT-UNIQUE-100",
        "timestamp": "2026-08-20T21:00:00+00:00",
        "student_id": "STU-002",
        "session_id": "SES-002",
        "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor",
        "data": {"window_title": "Visual Studio Code"},
    }

    result = validator.validate(valid_dict)
    assert result.is_valid is True
    assert result.event is not None
    assert result.event.event_id == "EVT-UNIQUE-100"


def test_validator_missing_required_fields():
    validator = EventValidator()
    incomplete_dict = {
        "event_id": "EVT-ERR-1",
        "student_id": "STU-001",
        # Missing timestamp, session_id, event_type, source, data
    }

    result = validator.validate(incomplete_dict)
    assert result.is_valid is False
    assert result.event is None
    assert any("Missing required field" in err for err in result.errors)


def test_validator_invalid_event_type():
    validator = EventValidator()
    invalid_dict = {
        "event_id": "EVT-ERR-2",
        "timestamp": "2026-08-20T21:00:00+00:00",
        "student_id": "STU-001",
        "session_id": "SES-001",
        "event_type": "HACKING_ATTEMPT",  # Invalid type
        "source": "test",
        "data": {},
    }

    result = validator.validate(invalid_dict)
    assert result.is_valid is False
    assert any("Invalid event_type" in err for err in result.errors)


def test_validator_invalid_timestamp():
    validator = EventValidator()
    invalid_dict = {
        "event_id": "EVT-ERR-3",
        "timestamp": "NOT-A-TIMESTAMP",
        "student_id": "STU-001",
        "session_id": "SES-001",
        "event_type": "FILE_CREATE",
        "source": "file_monitor",
        "data": {},
    }

    result = validator.validate(invalid_dict)
    assert result.is_valid is False
    assert any("Invalid ISO 8601 timestamp" in err for err in result.errors)


def test_validator_duplicate_event_id():
    validator = EventValidator()
    event_dict = {
        "event_id": "EVT-DUP-001",
        "timestamp": "2026-08-20T21:00:00+00:00",
        "student_id": "STU-001",
        "session_id": "SES-001",
        "event_type": "CLIPBOARD_COPY",
        "source": "clipboard_monitor",
        "data": {"content_type": "text", "content_length": 10},
    }

    # First validation -> Valid
    res1 = validator.validate(event_dict)
    assert res1.is_valid is True

    # Second validation with identical event_id -> Invalid duplicate
    res2 = validator.validate(event_dict)
    assert res2.is_valid is False
    assert any("Duplicate event_id" in err for err in res2.errors)

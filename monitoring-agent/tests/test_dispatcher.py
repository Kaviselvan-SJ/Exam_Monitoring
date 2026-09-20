import json
import os
import tempfile
import pytest

from core.event_bus import EventBus
from core.event_dispatcher import EventDispatcher
from models.event import TelemetryEvent, EventType


def test_dispatcher_valid_event_routing_and_statistics():
    with tempfile.TemporaryDirectory() as tmpdir:
        bus = EventBus()
        failed_log = os.path.join(tmpdir, "failed.jsonl")
        dispatcher = EventDispatcher(event_bus=bus, failed_log_path=failed_log)

        event = TelemetryEvent(
            student_id="STU-001",
            session_id="SES-001",
            event_type=EventType.PROCESS_START,
            source="process_monitor",
            data={"process_name": "python.exe", "pid": 1234},
        )

        success = dispatcher.dispatch(event)
        assert success is True
        assert bus.qsize() == 1

        stats = dispatcher.get_statistics_summary()
        assert stats["total_events"] == 1
        assert stats["invalid_events_count"] == 0
        assert stats["events_per_type"]["PROCESS_START"] == 1
        assert stats["events_per_source"]["process_monitor"] == 1
        assert stats["events_per_minute"] == 1


def test_dispatcher_invalid_event_logging():
    with tempfile.TemporaryDirectory() as tmpdir:
        bus = EventBus()
        failed_log = os.path.join(tmpdir, "failed.jsonl")
        dispatcher = EventDispatcher(event_bus=bus, failed_log_path=failed_log)

        invalid_event = {
            "event_id": "EVT-BAD-100",
            "timestamp": "INVALID_TIMESTAMP",
            "student_id": "STU-001",
            "session_id": "SES-001",
            "event_type": "UNKNOWN_EVENT",
            "source": "malicious",
            "data": {},
        }

        success = dispatcher.dispatch(invalid_event)
        assert success is False
        assert bus.qsize() == 0  # Invalid event NOT published to bus

        stats = dispatcher.get_statistics_summary()
        assert stats["total_events"] == 0
        assert stats["invalid_events_count"] == 1

        # Check failed log file
        assert os.path.exists(failed_log)
        with open(failed_log, "r", encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 1
        record = json.loads(lines[0])
        assert "errors" in record
        assert record["raw_data"]["event_id"] == "EVT-BAD-100"

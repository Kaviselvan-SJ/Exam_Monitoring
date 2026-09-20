import json
import os
import tempfile
import pytest
from core.event_bus import EventBus
from logger.raw_logger import RawLogger
from models.event import TelemetryEvent, EventType


def test_logger_directory_creation_and_append():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_path = os.path.join(tmpdir, "nested", "logs", "events.jsonl")
        bus = EventBus()
        raw_logger = RawLogger(log_path=log_path, event_bus=bus)

        event = TelemetryEvent(
            student_id="STU-001",
            session_id="SES-001",
            event_type=EventType.PROCESS_START,
            source="process_monitor",
            data={"process_name": "cmd.exe", "pid": 1234},
        )

        success = raw_logger.append_event(event)
        assert success is True
        assert os.path.exists(log_path)

        with open(log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 1
        parsed = json.loads(lines[0])
        assert parsed["event_id"] == event.event_id
        assert parsed["event_type"] == "PROCESS_START"
        assert parsed["data"]["process_name"] == "cmd.exe"


def test_logger_append_multiple_events():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_path = os.path.join(tmpdir, "events.jsonl")
        bus = EventBus()
        raw_logger = RawLogger(log_path=log_path, event_bus=bus)

        events = [
            TelemetryEvent(
                student_id="STU-001",
                session_id="SES-001",
                event_type=EventType.WINDOW_ACTIVE,
                source="window_monitor",
                data={"window_title": f"Window {i}", "process_name": "code.exe", "pid": 5000 + i},
            )
            for i in range(5)
        ]

        for ev in events:
            raw_logger.append_event(ev)

        with open(log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 5
        for i, line in enumerate(lines):
            parsed = json.loads(line)
            assert parsed["data"]["window_title"] == f"Window {i}"


def test_logger_handle_raw_line():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_path = os.path.join(tmpdir, "raw.jsonl")
        bus = EventBus()
        raw_logger = RawLogger(log_path=log_path, event_bus=bus)

        raw_json_str = '{"event_id":"EVT-RAW","student_id":"STU-1","session_id":"SES-1","event_type":"FILE_CREATE","source":"manual","data":{}}'
        assert raw_logger.append_raw_line(raw_json_str) is True

        with open(log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        assert len(lines) == 1
        assert "EVT-RAW" in lines[0]

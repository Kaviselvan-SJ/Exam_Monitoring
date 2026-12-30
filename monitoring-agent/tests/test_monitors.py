import os
import tempfile
import time
from unittest.mock import MagicMock, patch

import pytest
from core.event_bus import EventBus
from models.event import EventType
from monitors.process_monitor import ProcessMonitor
from monitors.window_monitor import WindowMonitor
from monitors.file_monitor import FileMonitor, ExamFileEventHandler
from monitors.clipboard_monitor import ClipboardMonitor


def test_process_monitor_logic():
    bus = EventBus()
    monitor = ProcessMonitor("STU-1", "SES-1", bus)

    # Mock baseline process snapshot
    initial_processes = {100: "system.exe", 200: "python.exe"}
    monitor._get_current_processes = MagicMock(return_value=initial_processes)
    monitor.on_start()

    assert len(monitor._known_processes) == 2

    # Simulate process 300 started, process 100 stopped
    new_processes = {200: "python.exe", 300: "notepad.exe"}
    monitor._get_current_processes = MagicMock(return_value=new_processes)
    monitor.poll_once()

    # Collect events published to bus
    events = []
    while True:
        ev = bus.get_event(block=False)
        if ev is None:
            break
        events.append(ev)

    assert len(events) == 2
    event_types = [e.event_type for e in events]
    assert EventType.PROCESS_START in event_types
    assert EventType.PROCESS_STOP in event_types

    start_evt = next(e for e in events if e.event_type == EventType.PROCESS_START)
    assert start_evt.data["pid"] == 300
    assert start_evt.data["process_name"] == "notepad.exe"

    stop_evt = next(e for e in events if e.event_type == EventType.PROCESS_STOP)
    assert stop_evt.data["pid"] == 100
    assert stop_evt.data["process_name"] == "system.exe"


def test_window_monitor_deduplication():
    bus = EventBus()
    monitor = WindowMonitor("STU-1", "SES-1", bus)

    mock_window_1 = (1001, "VS Code - main.py", "code.exe", 4000)
    monitor._get_active_window_info = MagicMock(return_value=mock_window_1)

    # First poll -> should emit WINDOW_ACTIVE
    monitor.poll_once()

    ev1 = bus.get_event(block=False)
    assert ev1 is not None
    assert ev1.event_type == EventType.WINDOW_ACTIVE
    assert ev1.data["window_title"] == "VS Code - main.py"

    # Second poll with SAME window -> should NOT emit duplicate
    monitor.poll_once()
    ev2 = bus.get_event(block=False)
    assert ev2 is None

    # Third poll with NEW window -> should emit WINDOW_ACTIVE
    mock_window_2 = (1002, "Google Chrome", "chrome.exe", 5000)
    monitor._get_active_window_info = MagicMock(return_value=mock_window_2)
    monitor.poll_once()

    ev3 = bus.get_event(block=False)
    assert ev3 is not None
    assert ev3.event_type == EventType.WINDOW_ACTIVE
    assert ev3.data["window_title"] == "Google Chrome"


def test_file_event_conversion():
    with tempfile.TemporaryDirectory() as tmpdir:
        bus = EventBus()
        file_monitor = FileMonitor("STU-1", "SES-1", bus, exam_directory=tmpdir)
        handler = ExamFileEventHandler(file_monitor, tmpdir)

        # Mock Watchdog FileCreatedEvent
        class MockEvent:
            is_directory = False
            src_path = os.path.join(tmpdir, "solution.py")

        handler.on_created(MockEvent())

        ev = bus.get_event(block=False)
        assert ev is not None
        assert ev.event_type == EventType.FILE_CREATE
        assert ev.data["filename"] == "solution.py"
        assert ev.data["extension"] == ".py"
        assert ev.data["relative_path"] == "solution.py"


def test_clipboard_monitor_metadata():
    bus = EventBus()
    monitor = ClipboardMonitor("STU-1", "SES-1", bus)

    monitor._get_sequence_number = MagicMock(return_value=1)
    monitor.on_start()

    # Sequence unchanged -> no event
    monitor.poll_once()
    assert bus.get_event(block=False) is None

    # A sequence change emits metadata by default.
    monitor._get_sequence_number = MagicMock(return_value=2)
    monitor._inspect_clipboard_metadata = MagicMock(return_value=("unicode_text", 120, "sample copied text"))
    monitor._clipboard_owner = MagicMock(return_value="Notepad.exe")

    monitor.poll_once()

    ev = bus.get_event(block=False)
    assert ev is not None
    assert ev.event_type == EventType.CLIPBOARD_COPY
    assert ev.data["content_type"] == "unicode_text"
    assert ev.data["content_length"] == 120
    assert "clipboard_excerpt" not in ev.data
    monitor._clipboard_owner.assert_not_called()
    assert ev.data["sequence_number"] == 2


def test_clipboard_monitor_retries_locked_clipboard_with_text_enabled():
    bus = EventBus()
    monitor = ClipboardMonitor("STU-1", "SES-1", bus, capture_text=True)
    monitor._get_sequence_number = MagicMock(return_value=1)
    monitor.on_start()
    monitor._get_sequence_number.return_value = 2
    monitor._clipboard_owner = MagicMock(return_value="Notepad.exe")
    monitor._inspect_clipboard_metadata = MagicMock(side_effect=[
        None, ("unicode_text", 29, "copied\npassword=example-value"),
    ])

    monitor.poll_once()
    assert bus.get_event(block=False) is None
    monitor.poll_once()
    event = bus.get_event(block=False)
    assert event.data["clipboard_excerpt"] == "copied\npassword=[REDACTED_CREDENTIAL]"
    assert event.data["sequence_number"] == 2
    assert event.data["clipboard_owner"] == "Notepad.exe"
    monitor.poll_once()
    assert bus.get_event(block=False) is None


def test_clipboard_privacy_sanitizer():
    """Verify clipboard monitor masks tokens, passwords, and sensitive keys."""
    from monitors.clipboard_monitor import sanitize_sensitive_clipboard

    clean_code = "def binary_search(arr, target):\n    return -1"
    assert sanitize_sensitive_clipboard(clean_code) == clean_code

    auth_header = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.xyz123"
    sanitized = sanitize_sensitive_clipboard(auth_header)
    assert "[REDACTED_CREDENTIAL]" in sanitized
    assert "eyJhbG" not in sanitized

    ghp_text = "git clone https://ghp_0123456789abcdefghijklmnopqrstuvwxyz@github.com/repo"
    sanitized_ghp = sanitize_sensitive_clipboard(ghp_text)
    assert "[REDACTED_CREDENTIAL]" in sanitized_ghp
    assert "ghp_" not in sanitized_ghp

    pwd_text = "password = secret_master_password_99"
    sanitized_pwd = sanitize_sensitive_clipboard(pwd_text)
    assert "[REDACTED_CREDENTIAL]" in sanitized_pwd
    assert "secret_master_password_99" not in sanitized_pwd




def test_blocked_process_is_reported_once_per_observed_lifetime():
    from core.event_bus import EventBus
    from models.event import EventType
    from monitors.process_monitor import ProcessMonitor

    bus = EventBus()
    monitor = ProcessMonitor("student", "exam", bus, blocked_applications=["editor"],
                             enforcement_mode="ALERT_ONLY")
    monitor._get_current_processes = MagicMock(return_value={5: "editor.exe", 6: "editor-helper.exe"})
    monitor.on_start()
    monitor.poll_once()
    monitor.poll_once()
    detection = bus.get_event(block=False)
    assert detection.event_type == EventType.BLOCKED_APPLICATION_DETECTED
    assert detection.data["application"] == "editor.exe"
    assert detection.data["incident_id"]
    assert bus.get_event(block=False) is None

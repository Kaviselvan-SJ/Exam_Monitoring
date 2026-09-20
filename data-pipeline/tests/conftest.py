import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
import pytest


@pytest.fixture
def synthetic_raw_jsonl():
    with tempfile.TemporaryDirectory() as tmpdir:
        jsonl_path = os.path.join(tmpdir, "raw_events.jsonl")
        
        base_time = datetime(2026, 8, 20, 21, 0, 0, tzinfo=timezone.utc)
        events = [
            # Session 1: Normal activity
            {
                "event_id": "EVT-101",
                "timestamp": (base_time).isoformat(),
                "student_id": "STU-001",
                "session_id": "SES-100",
                "event_type": "PROCESS_START",
                "source": "process_monitor",
                "data": {"process_name": "pycharm64.exe", "pid": 1000},
            },
            {
                "event_id": "EVT-102",
                "timestamp": (base_time + timedelta(seconds=5)).isoformat(),
                "student_id": "STU-001",
                "session_id": "SES-100",
                "event_type": "WINDOW_ACTIVE",
                "source": "window_monitor",
                "data": {"window_title": "PyCharm - main.py", "process_name": "pycharm64.exe"},
            },
            {
                "event_id": "EVT-103",
                "timestamp": (base_time + timedelta(seconds=10)).isoformat(),
                "student_id": "STU-001",
                "session_id": "SES-100",
                "event_type": "FILE_MODIFY",
                "source": "file_monitor",
                "data": {"file_path": "d:/project/main.py"},
            },
            # Session 2: Suspicious sequence (Search -> Copy -> Paste -> Modify in < 30s)
            {
                "event_id": "EVT-201",
                "timestamp": (base_time + timedelta(seconds=100)).isoformat(),
                "student_id": "STU-002",
                "session_id": "SES-200",
                "event_type": "SEARCH_QUERY",
                "source": "browser_extension",
                "data": {"query": "how to solve binary search"},
            },
            {
                "event_id": "EVT-202",
                "timestamp": (base_time + timedelta(seconds=105)).isoformat(),
                "student_id": "STU-002",
                "session_id": "SES-200",
                "event_type": "CLIPBOARD_COPY",
                "source": "clipboard_monitor",
                "data": {"char_count": 120},
            },
            {
                "event_id": "EVT-203",
                "timestamp": (base_time + timedelta(seconds=107)).isoformat(),
                "student_id": "STU-002",
                "session_id": "SES-200",
                "event_type": "CLIPBOARD_PASTE",
                "source": "clipboard_monitor",
                "data": {"char_count": 120},
            },
            {
                "event_id": "EVT-204",
                "timestamp": (base_time + timedelta(seconds=110)).isoformat(),
                "student_id": "STU-002",
                "session_id": "SES-200",
                "event_type": "FILE_MODIFY",
                "source": "file_monitor",
                "data": {"file_path": "d:/project/solution.py"},
            },
            # Duplicate Event ID to test deduplication
            {
                "event_id": "EVT-204",
                "timestamp": (base_time + timedelta(seconds=110)).isoformat(),
                "student_id": "STU-002",
                "session_id": "SES-200",
                "event_type": "FILE_MODIFY",
                "source": "file_monitor",
                "data": {"file_path": "d:/project/solution.py"},
            },
            # Invalid event (missing timestamp)
            {
                "event_id": "EVT-BAD",
                "student_id": "STU-003",
                "session_id": "SES-300",
                "event_type": "UNKNOWN_TYPE",
                "source": "test",
            }
        ]

        with open(jsonl_path, "w", encoding="utf-8") as f:
            for evt in events:
                f.write(json.dumps(evt) + "\n")

        yield jsonl_path

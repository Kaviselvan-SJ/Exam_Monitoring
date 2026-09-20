import sys
import os
import pandas as pd
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from features import (
    extract_application_features,
    extract_browser_features,
    extract_clipboard_features,
    extract_file_features,
    extract_timing_features,
    extract_sequence_features,
    extract_all_session_features,
)


def test_feature_extractions():
    base_time = datetime(2026, 8, 20, 21, 0, 0, tzinfo=timezone.utc)
    records = [
        {
            "event_id": "E1",
            "timestamp": base_time.isoformat(),
            "timestamp_dt": base_time,
            "student_id": "S1",
            "session_id": "SES-TEST",
            "event_type": "SEARCH_QUERY",
            "source": "browser",
            "data": {"query": "algo"},
        },
        {
            "event_id": "E2",
            "timestamp": (base_time + timedelta(seconds=2)).isoformat(),
            "timestamp_dt": base_time + timedelta(seconds=2),
            "student_id": "S1",
            "session_id": "SES-TEST",
            "event_type": "CLIPBOARD_COPY",
            "source": "clipboard",
            "data": {},
        },
        {
            "event_id": "E3",
            "timestamp": (base_time + timedelta(seconds=4)).isoformat(),
            "timestamp_dt": base_time + timedelta(seconds=4),
            "student_id": "S1",
            "session_id": "SES-TEST",
            "event_type": "CLIPBOARD_PASTE",
            "source": "clipboard",
            "data": {},
        },
        {
            "event_id": "E4",
            "timestamp": (base_time + timedelta(seconds=6)).isoformat(),
            "timestamp_dt": base_time + timedelta(seconds=6),
            "student_id": "S1",
            "session_id": "SES-TEST",
            "event_type": "FILE_MODIFY",
            "source": "file",
            "data": {"file_path": "code.py"},
        },
    ]

    session_df = pd.DataFrame(records)

    app_feats = extract_application_features(session_df)
    assert "process_start_count" in app_feats

    browser_feats = extract_browser_features(session_df)
    assert browser_feats["search_count"] == 1

    clip_feats = extract_clipboard_features(session_df)
    assert clip_feats["copy_count"] == 1
    assert clip_feats["paste_count"] == 1
    assert clip_feats["rapid_copy_paste_count"] == 1  # 2 seconds difference <= 3.0s

    file_feats = extract_file_features(session_df)
    assert file_feats["file_modify_count"] == 1

    timing_feats = extract_timing_features(session_df)
    assert timing_feats["session_duration"] == 6.0

    seq_feats = extract_sequence_features(session_df)
    assert seq_feats["suspicious_sequence_count"] == 1  # Search -> Copy -> Paste -> Modify in < 30s

    all_feats = extract_all_session_features("SES-TEST", session_df)
    assert all_feats["session_id"] == "SES-TEST"
    assert all_feats["student_id"] == "S1"
    assert "suspicious_sequence_count" in all_feats

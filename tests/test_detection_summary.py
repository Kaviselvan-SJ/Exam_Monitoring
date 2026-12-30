"""Offline reproductions of the dashboard case and common false positives."""
from datetime import datetime, timedelta, timezone

import pytest

from services.analysis_service import default_analysis_service as service

CODE = "def total_even(values):\n    return sum(value for value in values if value % 2 == 0)"


def event(i, kind, source, **data):
    when = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=i)
    return dict(session_id="exam", student_id="learner", event_id=f"{kind}-{i}",
                timestamp=when.isoformat(), event_type=kind, source=source, data=data)


def analyze(rows):
    result = service.analyze_session_events("exam", "learner", rows)
    assert result["analysis_status"] == "READY"
    return result


def windows(count, interval=1, alternate=False):
    return [event(i * interval, "WINDOW_ACTIVE", "window_monitor", window_title=str(i),
                  process_name="terminal.exe" if alternate and i % 2 else "editor.exe") for i in range(count)]


def process(i, name="chat.exe"):
    return event(i, "BLOCKED_APPLICATION_DETECTED", "process_monitor", application=name, incident_id=str(i))


def test_normal_top_class_does_not_clear_a_policy_finding():
    events = windows(64, alternate=True)
    events.extend(process(100 + 31 * i) for i in range(14))
    events.extend(event(i, "CLIPBOARD_COPY", "clipboard_monitor", content_type="text",
                        content_length=len(CODE), clipboard_excerpt=CODE) for i in (72, 88))
    events.extend(event(600+i, "PROCESS_START", "process_monitor") for i in range(601))
    events.append(event(1300, "STUDENT_SUBMITTED", "student_client_gui"))
    result = analyze(list(reversed(events)))
    assert result["coverage"] == {"received": 682, "analyzed": 681, "lifecycle": 1, "excluded": 0}
    assert result["ml_predicted_label"] == "NORMAL"
    assert result["ml_is_anomaly"] and result["ml_anomaly_score"] > result["ml_anomaly_threshold"]
    assert result["features"]["app_switch_count"] == 63
    assert result["features"]["code_copy_count"] == 2
    assert result["features"]["blocked_app_count"] == 14
    assert result["review_summary"]["score"] == result["risk_score"] == 0.86
    assert result["review_summary"]["headline"] == "Check restricted activity"
    assert result["review_summary"]["priority"] == "Urgent review"
    assert result["score_components"]["weighted"] < result["score_components"]["rule_floor"]
    assert "No matching foreground" in result["review_summary"]["reason"]


def test_process_children_and_follow_up_actions_are_not_independent_launches():
    rows = [process(i, "CHAT.EXE" if i % 2 else "chat.exe") for i in range(14)]
    rows.append(event(14, "APPLICATION_BLOCKED", "process_monitor", application="chat.exe", incident_id="0"))
    result = analyze(rows)
    assert result["features"]["blocked_process_count"] == 14
    assert result["features"]["blocked_app_count"] == 1
    assert result["risk_score"] == 0.70
    assert len(result["indicators"][0]["evidence_event_ids"]) == len(rows)
    assert analyze(rows + [process(20, "other.exe"), process(30)])["features"]["blocked_app_count"] == 3


@pytest.mark.parametrize("alternate,interval,peak,trigger", [
    (False, 1, 0, False), (True, 60, 1, False), (True, 4, 15, True), (True, 5, 12, False),
])
def test_only_rapid_changes_of_application_trigger_switch_rule(alternate, interval, peak, trigger):
    result = analyze(windows(64, interval=interval, alternate=alternate))
    assert result["features"]["context_switch_count"] == 63
    assert result["features"]["peak_app_switch_count"] == peak
    assert any(i["type"] == "HIGH_CONTEXT_SWITCHING" for i in result["indicators"]) == trigger


def test_ordinary_activity_has_no_anomaly_penalty():
    result = analyze(windows(2))
    assert not result["ml_is_anomaly"]
    assert result["score_components"]["anomaly"] == 0
    assert result["review_summary"]["priority"] == "Routine review"


def test_sequence_has_one_complete_chain_despite_repeated_events():
    rows = [event(i, kind, source) for i, (kind, source) in enumerate([
        ("SEARCH", "browser_extension"), ("SEARCH", "browser_extension"),
        ("CLIPBOARD_COPY", "clipboard_monitor"), ("CLIPBOARD_COPY", "clipboard_monitor"),
        ("CLIPBOARD_PASTE", "clipboard_monitor"), ("CLIPBOARD_PASTE", "clipboard_monitor"),
        ("FILE_MODIFY", "file_monitor"), ("FILE_MODIFY", "file_monitor"),
    ])]
    result = analyze(rows)
    assert result["features"]["suspicious_sequence_count"] == 1
    chain = next(i for i in result["indicators"] if i["type"] == "SUSPICIOUS_SEQUENCE_PATTERN")
    assert set(chain["evidence_event_ids"]) == {rows[i]["event_id"] for i in (1, 3, 5, 6)}


def test_model_outage_preserves_review_priority(monkeypatch):
    monkeypatch.setattr(service, "inference_engine", None)
    result = analyze([process(0)])
    assert result["risk_score"] is None
    assert result["review_summary"]["rules_only"]
    assert result["review_summary"]["score"] == 0.7
    assert result["ml_is_anomaly"] is None


@pytest.mark.parametrize("name,pid,delay,matched", [
    ("CHAT.exe", 101, 2, True), ("chat.exe", 102, 2, False),
    ("editor.exe", 101, 2, False), ("chat.exe", 101, 45, False),
])
def test_foreground_needs_identity_and_proximity(name, pid, delay, matched):
    blocked = process(0)
    blocked["data"]["pid"] = 101
    window = event(delay, "WINDOW_ACTIVE", "window_monitor", process_name=name, pid=pid)
    result = analyze([blocked, window])
    assert result["features"]["blocked_foreground_count"] == int(matched)
    assert (window["event_id"] in result["indicators"][0]["evidence_event_ids"]) == matched

from urllib.error import HTTPError, URLError
from time import time

from core.agent import MonitoringAgent
from core.capture_outbox import CaptureOutbox
from core.event_bus import EventBus
from core.http_dispatcher import HTTPEventDispatcher


def test_online_delivery_reuses_id_and_never_spools(tmp_path, monkeypatch):
    queue = tmp_path / "queue" / "events.jsonl"
    dispatcher = HTTPEventDispatcher(queue_path=str(queue), participation_token="credential")
    attempts = []

    def send(event):
        attempts.append(event["event_id"])
        if len(attempts) == 1:
            raise URLError("transient")
        return True

    monkeypatch.setattr(dispatcher, "_send", send)
    payload = {"event_id": "same-event"}
    assert dispatcher.dispatch_event(payload)
    assert attempts == ["same-event", "same-event"]

    def denied(event):
        attempts.append(event["event_id"])
        raise HTTPError(dispatcher.api_url, 403, "Forbidden", None, None)

    monkeypatch.setattr(dispatcher, "_send", denied)
    assert not dispatcher.dispatch_event(payload)
    assert len(attempts) == 3
    assert not queue.parent.exists()


def test_capture_outbox_survives_restart_and_deletes_only_on_receipt(tmp_path, monkeypatch):
    path = tmp_path / "capture.sqlite"
    event = {"event_id": "stable", "session_id": "exam", "data": {"example": "evidence"}}
    original = CaptureOutbox(path)
    original.store("https://lab.example/api/v1/events", "upload", event)

    def unavailable(envelope, event_id):
        raise URLError("LAN unavailable")

    restarted = CaptureOutbox(path)
    monkeypatch.setattr(restarted, "_send", unavailable)
    restarted.flush()
    assert restarted.counts("exam") == (1, 0)

    received = []
    monkeypatch.setattr("core.capture_outbox.time", lambda: time() + 90)
    monkeypatch.setattr(restarted, "_send", lambda envelope, event_id: received.append(envelope["event"]))
    restarted.flush()
    assert received == [event]
    assert CaptureOutbox(path).counts() == (0, 0)


def test_online_agent_uses_selected_workspace_and_reports_initial_health(tmp_path, monkeypatch):
    monkeypatch.setenv("EXAM_WORKSPACE", str(tmp_path / "lab"))
    agent = MonitoringAgent.for_online_exam({"student_id": "student", "session_id": "exam",
                                             "token": "credential"}, "https://lab.example/api/v1")
    assert agent.exam_directory == str(tmp_path / "lab")
    assert agent.http_dispatcher.api_url == "https://lab.example/api/v1/events"
    assert agent.capture_health() == {"ready_sensors": [], "lost_events": 0}
    assert EventBus().wait_for_idle(0)



def test_authoritative_exam_deadline_uses_monotonic_clock(monkeypatch):
    monkeypatch.setattr("core.agent.time.monotonic", lambda: 100)
    assert MonitoringAgent.online_deadline({
        "exam_end_time_iso": "2026-01-01T12:00:30+00:00",
        "server_time_iso": "2026-01-01T12:00:00+00:00",
    }) == 130



def test_online_heartbeat_jitter_respects_the_scheduled_cutoff(monkeypatch):
    monkeypatch.setattr("core.agent.time.monotonic", lambda: 100)
    monkeypatch.setattr("core.agent.uniform", lambda lower, upper: (lower + upper) / 2)
    assert MonitoringAgent.heartbeat_delay(200) == 12
    assert MonitoringAgent.heartbeat_delay(103) == 3
    assert MonitoringAgent.heartbeat_delay(99) == 0

import io
import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from uuid import uuid4

import pytest

from online_test_support import join_student, staff_headers, telemetry_headers
from services.llm_service import LLMReviewRequest, default_llm_service
from test_online_security import create_exam


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("ALLOW_EXTERNAL_AI_REVIEW", "true")
    return LLMReviewRequest(session_id="exam", session_code="test", session_name="lab",
                            student_id="student", student_name="candidate", roll_number="123")


def test_compact_prompt_retains_selected_evidence_and_full_counts(configured):
    events = [{"event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
               "event_type": "CLIPBOARD_COPY",
               "data": {"content_length": 240, "clipboard_excerpt": "private clipboard"}} for _ in range(100)]
    configured.timeline_summary = configured.clipboard_events = events
    configured.features = {"copy_count": 682}
    configured.indicators = [{"type": "CODE_COPY", "severity": "MEDIUM", "description": "Observed code",
                              "evidence_event_ids": [events[0]["event_id"], "unselected-event"]}]
    prompt = default_llm_service.build_verification_prompt(configured)
    assert all(prompt.count(e["event_id"]) == 1 for e in events)
    assert '"rules":["CODE_COPY"]' in prompt and '"copy_count": 682' in prompt
    assert "private clipboard" not in prompt and "unselected-event" not in prompt


@pytest.mark.parametrize(("err", "expected"), [
    (TimeoutError("private"), "timed out"),
    (URLError(TimeoutError("private")), "timed out"),
    (HTTPError("private", 429, "private", {}, None), "HTTP 429"),
    (ValueError("private"), "usable assessment"),
])
def test_fallback_is_sanitized(configured, monkeypatch, caplog, err, expected):
    def fail(*args, **kwargs):
        raise err

    monkeypatch.setattr("services.llm_service.urllib.request.urlopen", fail)
    review = default_llm_service.generate_review(configured)
    assert review.provider == "local_rules"
    assert expected in review.fallback_reason
    assert "private" not in review.model_dump_json() + caplog.text


def test_timed_out_revision_retains_reason_after_success(online_client, configured, monkeypatch):
    owner = staff_headers(online_client)
    exam = create_exam(online_client, owner)
    admission = join_student(online_client, exam, uuid4().hex)
    student = admission.json()["student_id"]
    response = online_client.post("/api/v1/events", headers=telemetry_headers(admission), json={
        "event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": exam, "student_id": student, "event_type": "WINDOW_ACTIVE",
        "source": "window_monitor", "data": {"process_name": "editor.exe"},
    })
    assert response.status_code == 201
    calls = []

    def mock_response(request, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            raise TimeoutError()
        result = {"candidates": [{"content": {"parts": [{"text": '{"assessment":"Review complete"}'}]}}]}
        return io.BytesIO(json.dumps(result).encode())

    monkeypatch.setattr("services.llm_service.urllib.request.urlopen", mock_response)
    url = f"/api/v1/exam-sessions/{exam}/students/{student}/llm-review"
    first = online_client.post(url, headers=owner).json()
    assert calls == [60]
    assert first["provenance"]["provider"] == "local_rules"
    assert "timed out" in first["provenance"]["fallback_reason"]
    second = online_client.post(url, headers=owner).json()
    assert second["provenance"]["provider"] == "gemini"
    assert second["provenance"]["fallback_reason"] is None
    archived = online_client.get(url, headers=owner, params={"review_id": first["review_id"]}).json()
    assert archived["provenance"] == first["provenance"]


@pytest.fixture
def gemini_outage(monkeypatch):
    from types import SimpleNamespace

    elapsed = []
    calls = []
    responses = []

    def send(request, timeout):
        calls.append((request.data, timeout))
        response = responses.pop(0)
        if isinstance(response, HTTPError):
            raise response
        body = {"candidates": [{"content": {"parts": [{"text": json.dumps(response)}]}}]}
        return io.BytesIO(json.dumps(body).encode())

    clock = SimpleNamespace(monotonic=lambda: sum(elapsed), sleep=elapsed.append, time=lambda: 0)
    monkeypatch.setattr("services.llm_service.time", clock)
    monkeypatch.setattr("services.llm_service.random.uniform", lambda low, high: 0.25)
    monkeypatch.setattr("services.llm_service.urllib.request.urlopen", send)
    return calls, elapsed, responses


def test_retry_recovers_with_same_prompt_and_remaining_budget(configured, gemini_outage):
    calls, waits, responses = gemini_outage
    responses.extend([
        HTTPError("private", 503, "busy", {}, None),
        HTTPError("private", 503, "busy", {}, None),
        {"assessment": "Recovered"},
    ])
    review = default_llm_service.generate_review(configured)
    assert review.provider == "gemini" and review.assessment == "Recovered"
    assert review.fallback_reason is None
    assert waits == [1.25, 2.25]
    assert [timeout for _, timeout in calls] == [60, 58.75, 56.5]
    assert len({payload for payload, _ in calls}) == 1


@pytest.mark.parametrize("after", ["6", "Thu, 01 Jan 1970 00:00:06 GMT"])
def test_retry_respects_server_delay(configured, gemini_outage, after):
    calls, waits, responses = gemini_outage
    responses.extend([HTTPError("private", 503, "busy", {"Retry-After": after}, None),
                      {"assessment": "Recovered"}])
    assert default_llm_service.generate_review(configured).provider == "gemini"
    assert waits == [6.25]
    assert calls[1][1] == 53.75


@pytest.mark.parametrize(("code", "after", "attempts"), [
    (503, "invalid", 3), (503, "120", 1), (403, "1", 1), (429, "1", 1),
])
def test_retry_stops_and_preserves_safe_fallback(configured, gemini_outage, code, after, attempts, caplog):
    calls, waits, responses = gemini_outage
    responses.extend(HTTPError("private", code, "private", {"Retry-After": after}, None) for _ in range(4))
    review = default_llm_service.generate_review(configured)
    assert len(calls) == attempts and len(waits) == attempts - 1
    assert review.provider == "local_rules" and f"HTTP {code}" in review.fallback_reason
    assert "private" not in review.model_dump_json() + caplog.text


def test_retries_create_one_revision_per_request(online_client, configured, gemini_outage):
    from test_activity_review import recorder

    owner = staff_headers(online_client)
    exam = create_exam(online_client, owner)
    route, send = recorder(online_client, exam, join_student(online_client, exam, uuid4().hex))
    send(0, "WINDOW_ACTIVE", "window_monitor", process_name="editor.exe")
    calls, _, responses = gemini_outage
    responses.extend(HTTPError("private", 503, "busy", {}, None) for _ in range(4))
    responses.append({"assessment": "Recovered"})
    first = online_client.post(route + "/llm-review", headers=owner).json()
    assert len(calls) == 3 and first["provenance"]["provider"] == "local_rules"
    assert "HTTP 503" in first["provenance"]["fallback_reason"]
    second = online_client.post(route + "/llm-review", headers=owner).json()
    assert len(calls) == 5 and second["provenance"]["provider"] == "gemini"
    history = online_client.get(route + "/review-history", headers=owner).json()
    assert [row["review_id"] for row in history["reviews"]] == [second["review_id"], first["review_id"]]

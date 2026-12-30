from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from online_test_support import join_student, staff_headers, telemetry_headers
from test_online_security import create_exam

CODE = "def sum_only_even_values(values):\n    return sum(value for value in values if value % 2 == 0)"


def recorder(client, exam, admission):
    start = datetime.now(timezone.utc) - timedelta(minutes=3)
    student = admission.json()["student_id"]

    def send(offset, kind, source, **data):
        payload = {
            "event_id": uuid4().hex, "session_id": exam, "student_id": student,
            "timestamp": (start + timedelta(seconds=offset)).isoformat(),
            "source": source, "event_type": kind, "data": data,
        }
        response = client.post("/api/v1/events", headers=telemetry_headers(admission), json=payload)
        assert response.status_code == 201, response.text
        return payload["event_id"]

    return f"/api/v1/exam-sessions/{exam}/students/{student}", send


def test_live_rule_scores_and_metadata_review(online_client):
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    route, send = recorder(client, exam, join_student(client, exam, uuid4().hex))

    def score():
        return client.get(route, headers=owner).json()["risk_score"]

    assert score() is None
    send(0, "WINDOW_ACTIVE", "window_monitor", process_name="editor")
    assert score() == 0
    send(1, "SEARCH", "browser_extension", domain="google.com")
    assert score() == 0.02
    file_id = send(18, "FILE_MODIFY", "file_monitor", filename="app.py")
    copy_id = send(10, "CLIPBOARD_COPY", "clipboard_monitor", content_type="unicode_text",
                   content_length=240, clipboard_excerpt=CODE)
    assert 0.4 <= score() < 0.65
    review = client.post(route + "/llm-review", headers=owner).json()
    assert review["evidence_summary"]["copy_then_edit_count"] == 1
    assert review["evidence_summary"]["web_then_copy_count"] == 1
    assert review["evidence_summary"]["excerpt_count"] == 0
    assert review["evidence_summary"]["paste_count"] == 0
    assert {file_id, copy_id} <= {r["event_id"] for r in review["relevant_events"]}
    assert "Exact code comparison was unavailable" in " ".join(review["limitations"])
    assert client.post(route + "/llm-review", headers=owner, json={"reference_code": CODE}).status_code == 422
    for offset in range(20, 25):
        send(offset, "BLOCKED_APPLICATION_DETECTED", "process_monitor", incident_id="one")
    single = score()
    assert 0.7 <= single < 0.9
    for offset in range(25, 40):
        send(offset, "BLOCKED_WEBSITE_ACCESS", "browser_extension", domain="example.org")
    assert single < score() < 1


def test_local_review_explains_relevance_and_owner(online_client, monkeypatch):
    monkeypatch.setenv("ALLOW_EXTERNAL_AI_REVIEW", "false")
    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner, capture_clipboard_text=True)
    route, send = recorder(client, exam, join_student(client, exam, uuid4().hex))
    copy_id = send(0, "CLIPBOARD_COPY", "clipboard_monitor", content_type="text",
                   content_length=len(CODE), clipboard_excerpt=CODE, clipboard_owner="Notepad.exe")
    response = client.post(route + "/llm-review", headers=owner,
                           json={"exam_question": "Return the sum of even numbers in a list."})
    assert response.status_code == 200, response.text
    review = response.json()
    assert "Possible parity solution" in review["assessment"]
    assert "Notepad.exe" in review["assessment"]
    assert review["evidence_summary"]["code_comparisons"][0]["ids"] == [copy_id]
    assert "sum_only_even_values" not in response.text


def test_exact_matches_are_exam_scoped_and_survive_provider_omission(online_client, monkeypatch):
    from services.llm_service import default_llm_service, LLMReviewResponse

    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner, capture_clipboard_text=True)
    route, send = recorder(client, exam, join_student(client, exam, uuid4().hex))
    first = send(0, "CLIPBOARD_COPY", "clipboard_monitor", content_type="text",
                 content_length=len(CODE), clipboard_excerpt=CODE)
    assert client.get(route, headers=owner).json()["risk_score"] == 0.22
    analysis = client.get(route + "/analysis", headers=owner).json()
    assert analysis["features"]["code_copy_count"] == 1
    assert analysis["features"]["shared_code_count"] == 0
    local = client.post(route + "/llm-review", headers=owner).json()
    assert "possible code reuse" in local["assessment"]
    assert local["relevant_events"][0]["event_id"] == first
    assert local["evidence_summary"]["blocked_website_violations"] == 0
    assert local["evidence_summary"]["blocked_application_violations"] == 0
    _, peer = recorder(client, exam, join_student(client, exam, uuid4().hex))
    other = peer(2, "CLIPBOARD_COPY", "clipboard_monitor", content_type="unicode_text",
                 content_length=len(CODE), clipboard_excerpt=CODE.replace("\n", "\r\n"))
    analysis = client.get(route + "/analysis", headers=owner).json()
    assert analysis["features"]["shared_code_count"] == 1
    assert analysis["risk_score"] >= 0.7
    assert other not in str(analysis)
    monkeypatch.setenv("ALLOW_EXTERNAL_AI_REVIEW", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "stub")

    def provider(prompt, key, request):
        assert "sum_only_even_values" not in prompt and "sum_only_even_values" not in request.model_dump_json()
        assert "SHARED_CODE" in prompt and "REFERENCE_MATCH" in prompt
        assert other not in prompt
        return LLMReviewResponse(session_id=exam, student_id=request.student_id,
                                 provider="gemini", assessment="No findings", requires_staff_review=False)

    monkeypatch.setattr(default_llm_service, "_call_gemini_api", provider)
    response = client.post(route + "/llm-review", headers=owner, json={"reference_code": CODE})
    assert response.status_code == 200, response.text
    review = response.json()
    assert review["provenance"]["provider"] == "gemini"
    assert review["requires_staff_review"] and "Exact code match" in review["assessment"]
    assert review["evidence_summary"]["reference_match_count"] == 1
    assert review["evidence_summary"]["shared_code_count"] == 1
    assert [r["event_id"] for r in review["relevant_events"]] == [first]
    assert other not in response.text and "sum_only_even_values" not in response.text
    reports = client.get(f"/api/v1/reports/{exam}", headers=owner).json()
    assert all(item["features"]["shared_code_count"] == 1 for item in reports["student_analyses"])


@pytest.mark.parametrize("change", ["same_student", "different_exam", "truncated", "partial", "redacted", "different_code", "short"])
def test_no_false_peer_match(change):
    from services.activity import shared_code_ids
    first = dict(session_id="exam", student_id="one", event_id="first", event_type="CLIPBOARD_COPY",
                 source="clipboard_monitor", data={"clipboard_excerpt": CODE})
    second = {**first, "student_id": "two", "event_id": "second", "data": first["data"].copy()}
    if change == "same_student":
        second["student_id"] = "one"
    elif change == "different_exam":
        second["session_id"] = "other"
    elif change == "truncated":
        second["data"]["text_truncated"] = True
    elif change == "partial":
        second["data"]["content_length"] = 2100
    elif change == "different_code":
        second["data"]["clipboard_excerpt"] = CODE.replace("== 0", "!= 0")
    else:
        text = CODE + " [REDACTED_CREDENTIAL]" if change == "redacted" else "print(1)"
        first["data"]["clipboard_excerpt"] = second["data"]["clipboard_excerpt"] = text
    assert not shared_code_ids([first, second])

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from online_test_support import join_student, staff_headers, telemetry_headers
from test_online_security import create_exam


def test_evidence_anchored_findings_and_review_history(online_client, monkeypatch):
    from services.llm_service import default_llm_service

    client = online_client
    owner = staff_headers(client)
    exam = create_exam(client, owner)
    a, b = (join_student(client, exam, uuid4().hex) for _ in range(2))
    subjects = {response.json()["student_id"]: response for response in (a, b)}
    first, second = subjects
    base = f"/api/v1/exam-sessions/{exam}/students"
    route = f"{base}/{first}"
    empty = client.get(route + "/analysis", headers=owner).json()
    assert empty["analysis_status"] == "NO_EVIDENCE" and empty["risk_score"] is None
    assert empty["ml_predicted_label"] is None
    assert client.post(route + "/llm-review", headers=owner).status_code == 409
    now = datetime.now(timezone.utc) - timedelta(seconds=10)

    def store(student_id, offset, kind, data, source):
        identifier = uuid4().hex
        response = client.post("/api/v1/events", headers=telemetry_headers(subjects[student_id]), json={
            "event_id": identifier, "timestamp": (now + timedelta(seconds=offset)).isoformat(),
            "session_id": exam, "student_id": student_id, "event_type": kind, "source": source, "data": data,
        })
        assert response.status_code == 201, response.text
        return identifier

    ordinary = store(first, 0, "SEARCH", {"domain": "google.com", "query": "documentation"}, "browser_extension")
    mislabeled = store(first, 0, "AI_TOOL_INTERACTION", {"domain": "google.com"}, "browser_extension")
    timeline = client.get(route + "/timeline", headers=owner).json()
    assert next(item for item in timeline if item["event_id"] == mislabeled)["event_type"] == "DOMAIN_VISIT"
    store(first, 1, "CLIPBOARD_COPY", {"content_length": 10}, "clipboard_monitor")
    store(second, 2, "CLIPBOARD_PASTE", {"content_length": 10}, "clipboard_monitor")
    store(second, 3, "FILE_MODIFY", {"path": "main.py"}, "file_monitor")
    assert "AI_SITE_INTERACTION" not in {item["type"] for item in client.get(route + "/analysis", headers=owner).json()["indicators"]}
    visit = store(first, 4, "DOMAIN_VISIT", {"domain": "chatgpt.com"}, "browser_extension")
    result = client.get(route + "/analysis", headers=owner).json()
    findings = {finding["type"]: finding for finding in result["indicators"]}
    assert findings["AI_SITE_INTERACTION"]["evidence_event_ids"] == [visit]
    assert len(result["model_version"]) == 64 and result["ml_probabilities"]
    report = client.get(f"/api/v1/reports/{exam}", headers=owner).json()
    for individual in report["student_analyses"]:
        assert individual["features"]["suspicious_sequence_count"] == 0
    assert report["analysis"]["student_count"] == 2

    original = default_llm_service.generate_review

    def generated(request):
        assert visit in {event["event_id"] for event in request.browser_events}
        review = original(request)
        review.relevant_events = [{"event_id": visit, "timestamp": "wrong"},
                                  {"event_id": "unrelated", "timestamp": "fake"}]
        return review

    monkeypatch.setattr(default_llm_service, "generate_review", generated)
    first_review = client.post(route + "/llm-review", headers=owner, json={"exam_question": "Task A"}).json()
    second_review = client.post(route + "/llm-review", headers=owner, json={"exam_question": "Task B"}).json()
    assert first_review["review_id"] != second_review["review_id"]
    assert set(first_review["provenance"]["snapshot_event_ids"]) >= {ordinary, visit}
    assert [item["event_id"] for item in first_review["relevant_events"]] == [visit]
    assert first_review["relevant_events"][0]["timestamp"].endswith("+00:00")
    original_revision = client.get(route + "/llm-review", headers=owner,
                                   params={"review_id": first_review["review_id"]}).json()
    assert original_revision["exam_question"] == "Task A"
    assert client.get(f"{base}/{second}/llm-review", headers=owner,
                      params={"review_id": first_review["review_id"]}).status_code == 404
    assert client.post(route + "/review", headers=owner, json={"review_status": "MADE_UP"}).status_code == 422
    for decision in ("UNDER_REVIEW", "CLEARED"):
        response = client.post(route + "/review", headers=owner, json={
            "review_status": decision, "notes": "Reviewed source events", "assessment_id": first_review["review_id"],
        })
        assert response.status_code == 200
    history = client.get(route + "/review-history", headers=owner).json()
    assert len(history["reviews"]) == 2
    assert [item["review_status"] for item in history["staff_decisions"]] == ["CLEARED", "UNDER_REVIEW"]
    assert history["staff_decisions"][0]["author_id"] == first_review["provenance"]["requester_id"]
    assert client.post(f"/api/v1/exam-sessions/{exam}/end", headers=owner, json={}).status_code == 200
    exported = client.get(f"/api/v1/reports/{exam}/students/{first}/export", headers=owner).json()
    assert len(exported["review_revisions"]) == 2
    assert len(exported["staff_decisions"]) == 2
    assert {event["student_id"] for event in exported["evidence"]} == {first}
    assert client.delete(f"/api/v1/exam-sessions/{exam}", headers=owner).status_code == 200
    from db.session import SessionLocal
    from models.db_models import AuditLogDB, LLMReviewDB

    with SessionLocal() as db:
        assert db.query(LLMReviewDB).filter_by(exam_session_id=exam).count() == 0
        decisions = db.query(AuditLogDB).filter_by(exam_session_id=exam, action="FACULTY_REVIEWED").all()
        assert len(decisions) == 2 and all("notes" not in row.details for row in decisions)



def test_unavailable_model_preserves_rule_evidence(monkeypatch):
    from services.analysis_service import default_analysis_service

    monkeypatch.setattr(default_analysis_service, "inference_engine", None)
    result = default_analysis_service.analyze_session_events("exam", "student", [{
        "event_id": "visit", "timestamp": "2026-01-01T12:00:00+00:00", "session_id": "exam",
        "student_id": "student", "source": "browser_extension", "event_type": "DOMAIN_VISIT",
        "data": {"domain": "chatgpt.com"},
    }])
    assert result["ml_status"] == "UNAVAILABLE" and result["risk_score"] is None
    assert result["indicators"][0]["evidence_event_ids"] == ["visit"]


def test_clipboard_excerpt_requires_exam_opt_in_and_staff_access(online_client, monkeypatch):
    from services.llm_service import default_llm_service

    client = online_client
    owner, stranger = staff_headers(client), staff_headers(client)
    for enabled in (False, True):
        exam = create_exam(client, owner, **({"capture_clipboard_text": True} if enabled else {}))
        admission = join_student(client, exam, uuid4().hex)
        assert admission.status_code == 200, admission.text
        assert admission.json()["capture_clipboard_text"] is enabled
        student = admission.json()["student_id"]
        route = f"/api/v1/exam-sessions/{exam}/students/{student}"
        contents = "Sample copied line\npassword=example-secret\n" + "a" * 2100
        response = client.post("/api/v1/events", headers=telemetry_headers(admission), json={
            "event_id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": exam, "student_id": student, "event_type": "CLIPBOARD_COPY", "source": "clipboard_monitor",
            "data": {"content_type": "unicode_text", "content_length": len(contents), "clipboard_excerpt": contents},
        })
        assert response.status_code == 201, response.text
        response = client.get(route + "/timeline", headers=owner)
        assert response.status_code == 200, response.text
        evidence = response.json()[0]["data"]
        assert evidence["content_length"] == len(contents)
        assert client.get(route + "/timeline", headers=stranger).status_code == 404
        if not enabled:
            assert "clipboard_excerpt" not in evidence
            continue
        excerpt = evidence["clipboard_excerpt"]
        assert excerpt.startswith("Sample copied line\npassword=[REDACTED_CREDENTIAL]\n")
        assert len(excerpt) == 2000 and evidence["text_truncated"] is True

        generate_review = default_llm_service.generate_review

        def review_without_excerpt(request):
            assert "Sample copied line" not in request.model_dump_json()
            return generate_review(request)

        monkeypatch.setattr(default_llm_service, "generate_review", review_without_excerpt)
        review = client.post(route + "/llm-review", headers=owner, json={"exam_question": "Task A"})
        assert review.status_code == 200, review.text
        assert client.post(f"/api/v1/exam-sessions/{exam}/end", headers=owner, json={}).status_code == 200
        exported = client.get(f"/api/v1/reports/{exam}/students/{student}/export", headers=owner)
        assert exported.status_code == 200, exported.text
        assert exported.json()["evidence"][0]["data"] == evidence

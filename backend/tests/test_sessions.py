import uuid


def test_exam_session_creation_and_lifecycle(test_client):
    code = f"CS101_TEST_{uuid.uuid4().hex[:6]}"
    # 1. Create Exam Session
    create_payload = {
        "session_name": "CS101 Final Exam",
        "session_code": code,
        "exam_type": "Programming Lab",
        "description": "Final term practical exam",
        "start_date": "2026-08-25",
        "start_time": "09:00 AM",
        "end_date": "2026-08-25",
        "end_time": "12:00 PM",
        "timezone": "Asia/Kolkata",
        "blocked_applications": ["discord.exe", "telegram.exe"],
        "blocked_websites": ["youtube.com", "chat.openai.com"],
        "enforcement_mode": "ALERT_AND_BLOCK",
        "notify_on_blocked_app": True,
        "notify_on_blocked_website": True,
        "notify_on_exam_ended": True,
    }
    res_create = test_client.post("/api/v1/exam-sessions", json=create_payload)
    assert res_create.status_code == 201
    session_data = res_create.json()
    assert session_data["session_code"] == code

    assert session_data["blocked_applications"] == ["discord.exe", "telegram.exe"]
    assert session_data["blocked_websites"] == ["youtube.com", "chat.openai.com"]

    session_id = session_data["session_id"]

    # 2. Get Exam Session details
    res_get = test_client.get(f"/api/v1/exam-sessions/{session_id}")
    assert res_get.status_code == 200
    assert res_get.json()["session_id"] == session_id

    # 3. Force End Exam Session
    end_payload = {"reason": "Exam concluded by faculty"}
    res_end = test_client.post(f"/api/v1/exam-sessions/{session_id}/end", json=end_payload)
    assert res_end.status_code == 200
    assert res_end.json()["status"] == "ENDED"


def test_get_nonexistent_exam_session(test_client):
    res = test_client.get("/api/v1/exam-sessions/SES-NONEXISTENT")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()

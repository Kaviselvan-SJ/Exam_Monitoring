# REST & WebSocket API Specification

Base URL: `http://localhost:8000/api/v1`  
Interactive OpenAPI UI: `http://localhost:8000/docs`  
ReDoc UI: `http://localhost:8000/redoc`

---

## 🔐 1. Authentication Endpoints

### Staff / Faculty Login
- **Endpoint**: `POST /auth/staff/login`
- **Payload**:
```json
{
  "email": "faculty@institution.edu",
  "password": "FacultyPass123!"
}
```
- **Response** `200 OK`:
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsIn...",
  "staff_id": "FACULTY-001",
  "name": "Dr. Alan Turing",
  "email": "faculty@institution.edu",
  "role": "STAFF",
  "message": "Staff authenticated successfully."
}
```

### Student Session Authentication / Join
- **Endpoint**: `POST /auth/student/login`
- **Payload**:
```json
{
  "session_id": "Python_lab_sec2_batch1",
  "roll_number": "23CSE101",
  "name": "John Doe",
  "password": "StudentPass123!"
}
```
- **Response** `200 OK`:
```json
{
  "status": "success",
  "student_id": "STU-9a1b2c3d",
  "exam_session_id": "ES-5e6f7g8h",
  "session_name": "Python Lab Section 2",
  "start_time": "2026-08-23T10:00:00Z",
  "end_time": "2026-08-23T12:00:00Z"
}
```

---

## 📋 2. Examination Session Management

### Create Exam Session
- **Endpoint**: `POST /exam-sessions`
- **Header**: `Authorization: Bearer <token>`
- **Payload**:
```json
{
  "session_name": "Python_lab_sec2_batch1",
  "session_code": "Python_lab_sec2_batch1",
  "exam_type": "Programming Lab",
  "description": "End semester programming lab examination",
  "start_date": "2026-08-23",
  "start_time": "10:00 AM",
  "end_date": "2026-08-23",
  "end_time": "12:00 PM",
  "timezone": "Asia/Kolkata"
}
```

### List Faculty Exam Sessions
- **Endpoint**: `GET /exam-sessions`
- **Header**: `Authorization: Bearer <token>`

### Terminate Session (Force-End)
- **Endpoint**: `POST /exam-sessions/{session_id}/end`
- **Header**: `Authorization: Bearer <token>`
- **Payload**:
```json
{
  "reason": "FACULTY_TERMINATED"
}
```

---

## 📡 3. Telemetry Ingestion

### Ingest Telemetry Event
- **Endpoint**: `POST /events`
- **Payload**:
```json
{
  "event_id": "UUID-v4-string",
  "timestamp": "2026-08-23T10:05:00Z",
  "student_id": "STU-9a1b2c3d",
  "session_id": "ES-5e6f7g8h",
  "event_type": "CLIPBOARD_PASTE",
  "source": "windows_agent",
  "data": {
    "text_length": 120,
    "application": "Code.exe"
  }
}
```
- **Response** `200 OK`:
```json
{
  "status": "success",
  "event_id": "UUID-v4-string",
  "processed_at": "2026-08-23T10:05:00.123456Z"
}
```

### Heartbeat Ping
- **Endpoint**: `POST /events/heartbeat`
- **Payload**:
```json
{
  "exam_session_id": "ES-5e6f7g8h",
  "student_id": "STU-9a1b2c3d",
  "status": "MONITORING"
}
```
- **Response** `200 OK`:
```json
{
  "session_status": "ACTIVE"
}
```

---

## 🧠 4. Risk Analysis & AI Review

### Get Student Risk Analysis
- **Endpoint**: `GET /exam-sessions/{session_id}/students/{student_id}/analysis`
- **Response**: Risk score (0-100), risk level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), indicator breakdowns, and ML predictions.

### Trigger Secondary LLM Review
- **Endpoint**: `POST /exam-sessions/{session_id}/students/{student_id}/llm-review`
- **Response**: Structured assessment, timeline analysis, innocent hypotheses, and recommended review actions.

### Submit Faculty Review Status
- **Endpoint**: `POST /exam-sessions/{session_id}/students/{student_id}/review`
- **Header**: `Authorization: Bearer <token>`
- **Payload**:
```json
{
  "review_status": "REVIEWED",
  "notes": "Verified source code diff; clipboard paste was boilerplate library setup."
}
```

---

## ⚡ 5. Real-Time WebSockets

### Live Faculty Notification Stream
- **URL**: `ws://localhost:8000/api/v1/ws/notifications`
- **Messages**: High-priority real-time alerts pushed on critical events (e.g. `BLOCKED_APPLICATION_DETECTED`, `BLOCKED_WEBSITE_ACCESS`, `EXAM_ENDED`).

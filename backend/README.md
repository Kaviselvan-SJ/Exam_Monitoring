# Module 3 & 4: FastAPI Backend & Database Layer

A RESTful API built with Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, and Uvicorn for managing authorized examination sessions and ingesting standardized telemetry events.

---

## 🏗️ Architecture & Features

- **FastAPI Framework**: High-performance async REST API with interactive Swagger docs (`/docs`) and ReDoc (`/redoc`).
- **PostgreSQL Database**: Relational storage powered by SQLAlchemy 2.x and Alembic migrations.
  - Tables: `students`, `exams`, `sessions`, `events`, `predictions`.
  - High-performance indexing on `events` (`session_id`, `timestamp`, `event_type`).
  - Native `JSONB` support for event payloads and session metadata.
- **Dual Persistence Architecture**: Ingested events are persisted BOTH to PostgreSQL AND appended to raw JSONL log files (`data/raw/`), ensuring full data auditability.
- **Standardized Ingestion**: Accepts and validates standardized Module 2 telemetry events without modifying raw event payloads.
- **Idempotent Handling**: Graceful deduplication for existing `event_id` records.


---

## ⚙️ Installation & Running

1. Navigate to the root directory:
   ```powershell
   cd d:\Exam_Monitoring
   ```
2. Start PostgreSQL container via Docker Compose:
   ```powershell
   docker-compose up -d
   ```
3. Install dependencies:
   ```powershell
   pip install -r backend/requirements.txt
   ```
4. Run Alembic Database Migrations:
   ```powershell
   cd backend
   alembic upgrade head
   cd ..
   ```
5. Start the server using Uvicorn:
   ```powershell
   uvicorn backend.app.main:app --reload --port 8000
   ```


The API will be available at `http://127.0.0.1:8000` with interactive API docs at `http://127.0.0.1:8000/docs`.

---

## 🧪 Running Automated Tests

Run `pytest` on the `backend/tests/` directory:
```powershell
python -m pytest backend/tests/ -v
```

---

## 💻 cURL Usage Examples for Every Endpoint

### 1. Health Check
```bash
curl -X GET "http://127.0.0.1:8000/api/v1/health" \
     -H "Accept: application/json"
```
**Response**:
```json
{
  "status": "ok",
  "version": "1.0.0",
  "timestamp": "2026-08-20T21:30:00.000000+00:00"
}
```

### 2. Start Examination Session (`POST /api/v1/sessions/start`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/sessions/start" \
     -H "Content-Type: application/json" \
     -d '{
       "student_id": "STUDENT-001",
       "exam_id": "EXAM-CS101",
       "metadata": {
         "course": "Computer Science 101",
         "room": "Lab-B"
       }
     }'
```
**Response**:
```json
{
  "session_id": "SES-8a9b0c1d2e3f",
  "student_id": "STUDENT-001",
  "exam_id": "EXAM-CS101",
  "status": "ACTIVE",
  "start_time": "2026-08-20T21:30:00.123456+00:00",
  "end_time": null,
  "event_count": 0,
  "metadata": {
    "course": "Computer Science 101",
    "room": "Lab-B"
  }
}
```

### 3. Get Session Details (`GET /api/v1/sessions/{session_id}`)
```bash
curl -X GET "http://127.0.0.1:8000/api/v1/sessions/SES-8a9b0c1d2e3f" \
     -H "Accept: application/json"
```

### 4. Ingest Telemetry Event (`POST /api/v1/events`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/events" \
     -H "Content-Type: application/json" \
     -d '{
       "event_id": "EVT-1a2b3c4d5e6f",
       "timestamp": "2026-08-20T21:32:00.000000+00:00",
       "student_id": "STUDENT-001",
       "session_id": "SES-8a9b0c1d2e3f",
       "event_type": "WINDOW_ACTIVE",
       "source": "window_monitor",
       "data": {
         "window_title": "Visual Studio Code - main.py",
         "process_name": "Code.exe",
         "pid": 4512
       }
     }'
```
**Response**:
```json
{
  "status": "success",
  "event_id": "EVT-1a2b3c4d5e6f",
  "processed_at": "2026-08-20T21:32:00.100000+00:00"
}
```

### 5. Get Session Events (`GET /api/v1/sessions/{session_id}/events`)
```bash
curl -X GET "http://127.0.0.1:8000/api/v1/sessions/SES-8a9b0c1d2e3f/events" \
     -H "Accept: application/json"
```

### 6. End Examination Session (`POST /api/v1/sessions/end`)
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/sessions/end" \
     -H "Content-Type: application/json" \
     -d '{
       "session_id": "SES-8a9b0c1d2e3f",
       "reason": "Student completed exam"
     }'
```
**Response**:
```json
{
  "session_id": "SES-8a9b0c1d2e3f",
  "student_id": "STUDENT-001",
  "exam_id": "EXAM-CS101",
  "status": "COMPLETED",
  "start_time": "2026-08-20T21:30:00.123456+00:00",
  "end_time": "2026-08-20T21:45:00.654321+00:00",
  "event_count": 1,
  "metadata": {
    "course": "Computer Science 101",
    "room": "Lab-B",
    "end_reason": "Student completed exam"
  }
}
```

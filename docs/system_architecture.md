# System Architecture & Technical Specifications

This document outlines the complete architectural design, component interactions, security layers, and data flows of the **AI-Assisted Academic Cheating Detection Through Behavioral Activity Monitoring** system.

---

## 🏛️ High-Level System Architecture

```
                      +------------------------------------------+
                      |         Student Windows Machine          |
                      |                                          |
                      |  +--------------------+  +------------+  |
                      |  |  Monitoring Agent  |  |   Chrome   |  |
                      |  |    (Desktop GUI    |  | Extension  |  |
                      |  |     / Service)     |  | (Edge/Brave|  |
                      |  +---------+----------+  +-----+------+  |
                      +------------|-------------------|---------+
                                   | HTTP Telemetry    | HTTP Telemetry
                                   v                   v
                    +----------------------------------------------+
                    |           FastAPI Ingestion Gateway          |
                    |                 Port: 8000                   |
                    +----------------------+-----------------------+
                                           |
                    +----------------------+-----------------------+
                    |                      |                       |
                    v                      v                       v
             +--------------+       +--------------+        +--------------+
             | SQLite / PG  |       |  Raw JSONL   |        |  WebSocket   |
             | Relational DB|       | Audit Logs   |        | Notification |
             +-------+------+       +--------------+        +-------+------+
                     |                                              |
                     +---------------------+                        |
                                           v                        v
                    +----------------------------------------------+
                    |  Data Cleaning & Feature Engineering Pipeline|
                    +----------------------+-----------------------+
                                           |
                                           v
                    +----------------------------------------------+
                    |       ML Detection & Inference Engine        |
                    | (Isolation Forest + XGBoost / Logistic Reg)  |
                    +----------------------+-----------------------+
                                           |
                                           v
                    +----------------------------------------------+
                    |            Rule-Based Risk Engine            |
                    |       (Weights, Indicators, Heuristics)      |
                    +----------------------+-----------------------+
                                           |
                                           v
                    +----------------------------------------------+
                    |             LLM Review Secondary             |
                    |       (Explainable Anomaly Summarizer)       |
                    +----------------------+-----------------------+
                                           |
                                           v
                    +----------------------------------------------+
                    |          React Faculty Web Dashboard         |
                    |             (Vite, Recharts, WSS)            |
                    +----------------------------------------------+
```

---

## 📦 Component Breakdown

### 1. Monitoring Agent (`monitoring-agent/`)
- **Technology**: Python 3.12, PyWin32, Psutil, Watchdog, Tkinter, PyInstaller.
- **Monitors**:
  - `ProcessMonitor`: Tracks background and foreground process executions, flagging disallowed tools (chat applications, unauthorized IDE extensions, screen recorders).
  - `WindowMonitor`: Tracks foreground window focus transitions and captures window titles for examination workspace alignment.
  - `FileMonitor`: Monitors write operations strictly within the specified authorized exam directory (`data/exam_workspace`).
  - `ClipboardMonitor`: Monitors copy/paste operations; records metadata (character count, timestamps, source application) without capturing sensitive user clipboard contents.
- **Student Desktop Application** (`student_desktop_app.py`):
  - Standalone desktop client providing PIN/session-code authentication, session timer, live status indicator, and graceful cleanup on exam completion.
  - Packaged as a portable Windows binary (`StudentExamClient.exe`).

### 2. Browser Extension (`browser-extension/`)
- **Technology**: Manifest V3, TypeScript, WebExtension APIs.
- **Features**:
  - Monitors navigation, search queries (Google, Bing, DuckDuckGo), and active tab changes.
  - Flags unauthorized external AI assistance tools (e.g. ChatGPT, Claude, Gemini, Stack Overflow) during active exam sessions.
  - Sends normalized telemetry payloads directly to the backend ingestion endpoint.

### 3. FastAPI Ingestion & Control Plane (`backend/`)
- **Technology**: FastAPI, SQLAlchemy 2.x, Pydantic v2, SQLite / PostgreSQL, Alembic, Uvicorn.
- **Key Modules**:
  - `routers/auth.py`: Faculty JWT authentication and student session join verification.
  - `routers/exam_sessions.py`: CRUD lifecycle for exams, student join approvals, force-termination, and live status.
  - `routers/events.py`: Standardized high-throughput telemetry ingestion (`POST /api/v1/events`), heartbeat ping handling (`POST /api/v1/events/heartbeat`).
  - `routers/websocket.py`: Broadcast channel for real-time alerts to faculty dashboards.
  - `services/analysis_service.py`: Automated orchestration of data cleaning, feature extraction, ML inference, and risk scoring.
  - `services/llm_service.py`: Secondary AI evaluation generating human-readable narrative explanations and counter-explanations.

### 4. Data Processing & Feature Pipeline (`data-pipeline/`)
- **Technology**: Pandas, NumPy.
- **Features Extracted**:
  - Focus switch frequency and window dwell time distribution.
  - Copy/paste volume, frequency, and cross-application latency (e.g., edge-to-IDE paste speed).
  - Search query frequency and prohibited domain interaction counts.
  - File modification cadence and burstiness.

### 5. Machine Learning Models (`ml/`)
- **Supervised Classifier**: Multi-class model (XGBoost / Logistic Regression / Random Forest) trained on synthetic examination profiles (`NORMAL`, `NORMAL_WITH_REFERENCE`, `SUSPICIOUS`, `AI_ASSISTED`).
- **Unsupervised Anomaly Detector**: Isolation Forest identifying novel behavioural deviations from typical lab session patterns.
- **Model Artifacts**: Stored in `ml/models/` (`best_model.pkl`, `isolation_forest.pkl`, `preprocessor.pkl`, `feature_names.json`).

### 6. Risk Scoring Engine (`risk_engine/`)
- **Configurable Risk Matrix**:
  - `LOW` (0–29): Normal behavior within baseline variance.
  - `MEDIUM` (30–64): Occasional secondary reference lookups or minor dwell anomalies.
  - `HIGH` (65–84): Frequent copy-paste bursts, rapid context switching to unauthorized tools.
  - `CRITICAL` (85–100): Direct AI tool interaction, rapid code copy-paste, unauthorized process executions.
- **Output**: Deterministic risk score, category breakdown, primary risk factors, and recommended faculty actions.

### 7. Faculty Review Dashboard (`dashboard/`)
- **Technology**: React 18, Vite, TypeScript, Lucide React, Recharts.
- **Views**:
  - Real-time live session overview and student monitoring status.
  - Deep-dive student analysis: timeline playback, risk breakdowns, anomaly charts, copy-paste latency graphs.
  - AI secondary review panel with alternative innocent hypotheses.
  - Instant session termination and faculty audit sign-off.

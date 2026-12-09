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


## Online audit implementation status

Phase 1 adds fail-closed staff access, creator/admin exam scoping, explicit
student roster provisioning, participation-bound telemetry, authenticated
notification delivery, clipboard metadata filtering, and explicit database
migration and readiness checks. These changes supersede earlier architecture
examples that describe demo staff logins or fallback database operation.

| Audit finding | Current status |
| --- | --- |
| C01 | Staff login, logout, token invalidation and unknown-account rejection are exercised by API tests. Login replaces the existing staff session. |
| C02 | Creator/admin scope is enforced across exam evidence and mutations. The legacy session API requires admin access. Lab assignment and tenant isolation remain G01 work. |
| C03 | Student join requires a provisioned password and exam assignment. Uploads and heartbeats are bound to the participation. The browser and Windows clients use the new contract. Managed endpoint verification remains open. |
| C04 | WebSocket handshakes and fan-out authorize staff and exam scope. Cross-worker delivery and replay remain G02 work. |
| C05 | New clipboard events retain metadata. Supported exam and report endpoints filter legacy clipboard payloads. External provider input is minimized and opt-in. Historical data, endpoint logs and backups need a retention decision. |
| H01 | The API requires a migrated database and never substitutes local SQLite for a failed primary connection. Fresh and legacy SQLite migrations are tested. PostgreSQL rehearsal and legacy data reconciliation remain open. |
| H04 | Ended exam deletion removes the exam evidence and retains an audit entry. The populated repository database is still present pending a retention and distribution decision. |
| H05 | Configuration requires a signing secret and explicit database migration. Partial readiness and versioned schema are implemented. Dependency locking, deployment edge controls and production operations verification remain open. |
| J01 | Python tests use an isolated migrated database. Negative access tests, authenticated telemetry, evidence export and purge are covered. Real endpoint recovery and load coverage remain open. |
| D01 and H02 | Submission now requires an API acknowledgement, and retries reuse the submission event ID. A dedicated completion protocol, recovery semantics, and production concurrency verification remain open. |

After an exam ends, a permitted staff member can download an individual JSON
record containing UTC evidence timestamps, the live rule score where available,
analysis and the staff disposition. The export uses the existing analysis engine.
The audit findings on model assumptions and calibration still apply. Staff can
then delete the ended exam through its roster or session list. Backups and copies
downloaded to a workstation remain subject to their own retention settings.

### Phase 1 files

- Database and startup ? backend/alembic/env.py, backend/alembic/versions/001_initial_schema.py, backend/alembic/versions/002_online_baseline.py, backend/app/config.py, backend/app/db/session.py, backend/app/main.py, backend/app/models/db_models.py, backend/requirements.txt.
- Backend access and evidence ? backend/app/provision.py, backend/app/repositories/exam_session_repository.py, backend/app/routers/admin.py, backend/app/routers/auth.py, backend/app/routers/events.py, backend/app/routers/exam_sessions.py, backend/app/routers/health.py, backend/app/routers/reports.py, backend/app/routers/sessions.py, backend/app/routers/websocket.py, backend/app/schemas/event.py, backend/app/services/exam_session_service.py, backend/app/services/llm_service.py, backend/app/utils/evidence.py, backend/app/utils/security.py.
- Browser and desktop ? browser-extension/manifest.json, browser-extension/src/background.ts, browser-extension/src/popup.html, browser-extension/src/popup.ts, monitoring-agent/core/agent.py, monitoring-agent/core/http_dispatcher.py, monitoring-agent/core/online_http.py, monitoring-agent/monitors/clipboard_monitor.py, monitoring-agent/student_app.py, monitoring-agent/student_desktop_app.py.
- Dashboard ? dashboard/src/api/client.ts, dashboard/src/components/NotificationCenter.tsx, dashboard/src/pages/SessionDetails.tsx, dashboard/src/pages/SessionList.tsx, dashboard/vite.config.ts.
- Tests ? conftest.py, backend/tests/conftest.py, backend/tests/test_events.py, monitoring-agent/tests/test_monitors.py, tests/online_test_support.py, tests/test_audit_verification_suite.py, tests/test_end_to_end_flow.py, tests/test_online_migration.py, tests/test_online_security.py.
- Documentation ? docs/deployment_guide.md and docs/system_architecture.md.

The next implementation phase is the reliable single-exam workflow, including
capture health, policy accuracy, bounded delivery, and a completion protocol.
Model correction, tenant onboarding, multi-worker delivery, dashboard redesign,
and full-duration load qualification remain later phases.


## Phase 2 online examination workflow

| Finding | Implementation and verification scope |
| --- | --- |
| D01, H02 | An authenticated submission records completion and its evidence event in one transaction. Reusing the same submission ID returns the original acknowledgement. New telemetry stops after submission. The desktop pauses its producers, drains its online queue with a deadline, and resumes capture on a retryable failure. Force-end preserves its first timestamp and audit entry. PostgreSQL concurrency rehearsal remains open. |
| D02, D08 | Desktop and browser heartbeats independently report source availability. The server derives signed-in, healthy, degraded, disconnected, submitted, and ended states. Clients stop capture by the scheduled cutoff when server contact is unavailable. The roster shows the available sensors and reported loss. Desktop and CLI use one online configuration path with an explicit watched workspace. Managed Windows and extension restart verification remain open. |
| D03 | Windows policies match executable names and report a continuous observation once. Detection and enforcement action share an incident ID and count once. Browser policies match domain boundaries. Alert-only does not redirect, and blocking mode redirects after navigation and server acknowledgement. Pre-navigation managed enforcement is still open. |
| D09 | Both online clients bound in-memory work and retry transient sends once using the original event ID. Windows reports validation, queue and send loss. The browser reports delivery loss through its heartbeat. Abrupt browser termination or submission while browser delivery is pending can still create a gap. Existing loss counts are retained as a high-water mark across restarts, so cumulative loss across processes is not yet measured. |
| D10 | The admin-only legacy file API can round-trip and list its original session format. Historical imports into the online exam model remain open because existing records lack reliable participation mappings. |
| E01?E03 | Exam lists and reports use the server clock, schedules explicitly use Asia/Kolkata, and evidence exports keep offset-aware timestamps. The desktop exposes the watched workspace. Browser tests exercise the manifest worker source. Clipboard remains a change sensor with no paste destination and polling can miss short activities. |

There is one online participation authority in the backend. The browser stops
pairing on a terminal heartbeat, while staff evidence distinguishes a completed
student submission from an ended exam. Browser and desktop share the manually
paired credential for this phase. A separately scoped browser credential and
an explicit browser drain at submission remain follow-up work.

### Phase 2 files

- Backend ? backend/alembic/versions/003_online_capture.py, backend/app/main.py, backend/app/models/db_models.py, backend/app/repositories/exam_session_repository.py, backend/app/routers/admin.py, backend/app/routers/events.py, backend/app/routers/exam_sessions.py, backend/app/routers/health.py, backend/app/routers/reports.py, backend/app/routers/sessions.py, backend/app/services/exam_session_service.py, backend/app/services/session_service.py, backend/app/services/storage_service.py.
- Browser ? browser-extension/manifest.json, browser-extension/src/background.ts, browser-extension/src/popup.ts, browser-extension/src/restricted.html, browser-extension/tests/background.test.ts.
- Desktop ? monitoring-agent/core/agent.py, monitoring-agent/core/event_bus.py, monitoring-agent/core/event_dispatcher.py, monitoring-agent/core/http_dispatcher.py, monitoring-agent/logger/raw_logger.py, monitoring-agent/monitors/base_monitor.py, monitoring-agent/monitors/clipboard_monitor.py, monitoring-agent/monitors/process_monitor.py, monitoring-agent/monitors/window_monitor.py, monitoring-agent/student_app.py, monitoring-agent/student_desktop_app.py, monitoring-agent/tests/test_monitors.py, monitoring-agent/tests/test_online_delivery.py.
- Dashboard and analytics ? dashboard/src/types/index.ts, dashboard/src/pages/SessionDetails.tsx, data-pipeline/src/features.py.
- Integration and documentation ? tests/test_online_capture.py, docs/deployment_guide.md and docs/system_architecture.md.

### Phase 2 verification

The full Python suite passed 71 tests using an isolated migrated SQLite
database. TypeScript and Vite built the dashboard. The extension TypeScript
build and all 8 Jest tests passed, including tests of the manifest worker.
PyInstaller built the Windows client with optional-import warnings. The
local Docker engine was unavailable, so PostgreSQL lock behavior and managed
Windows and browser runtime verification remain release gates.


## Phase 3 evidence and review

| Finding | Implemented and remaining |
| --- | --- |
| D04 | Recognized AI-service navigation requires a browser observation and a matching domain boundary. Ordinary searches, browser titles, and predicted labels cannot trigger the observed navigation rule. Other rule findings cite the event IDs that contributed to their counts. |
| D05 | Isolation Forest now uses an inverted fixed-range sample score. The same input produces the same score alone or in a batch. The value is a ranking signal. |
| D06 | Evidence coverage and inference availability are explicit. A failed or missing model leaves predictions and the composite score empty while retaining rule findings. Available results include the artifact fingerprint, score method, and uncalibrated class probabilities. |
| D07 | Exam JSON reports compute student analyses independently and summarize status and risk-level counts. The CSV export reads evidence directly. An individual download contains evidence timestamps, rule and model output, assisted assessment revisions, and staff decisions. |
| H03 | Assessment generation is append-only and records the requester, provider, model, evidence cutoff, selected and full snapshot event IDs, and the analysis snapshot. Returned citations must match selected event IDs. Staff decisions and their audit revisions commit together and can reference an assessment. Pre-existing review rows retain their legacy provenance state. |
| F02 | The student UI exposes coverage, rules, model prediction, cited observations, assisted assessment revisions, and staff decisions. The timeline shows timestamped observations in a table with expandable details. Wider dashboard redesign still belongs to the multi-lab phase. |
| I01 | Training now uses distinct training, validation, and held-out partitions. Repeated student IDs stay within a single partition. Validation selects the model. The held-out test evaluates the selected model. Artifact provenance includes the dataset fingerprint. Synthetic execution succeeded. Representative institutional data and calibration are pending. |

A current analysis result can differ from the one cited in a saved revision. The individual student export includes both the current result and each historical analysis snapshot. Retaining exam evidence preserves the source events referenced by assessments. Purging an exam removes its assessments and the notes stored in decision audit records while retaining decision metadata and the deletion audit.

### Phase 3 files

- Backend and migration ? backend/alembic/versions/004_review_provenance.py, backend/app/main.py, backend/app/models/db_models.py, backend/app/repositories/exam_session_repository.py, backend/app/routers/events.py, backend/app/routers/exam_sessions.py, backend/app/routers/health.py, backend/app/routers/reports.py, backend/app/routers/sessions.py, backend/app/schemas/exam_session.py, backend/app/services/analysis_service.py, backend/app/services/llm_service.py, backend/app/utils/evidence.py.
- Feature extraction, rules and ML ? data-pipeline/src/features.py, risk_engine/src/explanation.py, risk_engine/src/indicators.py, ml/src/anomaly.py, ml/src/inference.py, ml/src/train.py.
- Dashboard ? dashboard/src/api/client.ts, dashboard/src/pages/StudentAnalysis.tsx, dashboard/src/pages/StudentTimeline.tsx, dashboard/src/pages/LLMReviewPage.tsx, dashboard/src/types/index.ts.
- Verification ? tests/test_audit_verification_suite.py, tests/test_review_evidence.py, risk_engine/tests/test_indicators.py, ml/tests/test_models.py, ml/tests/test_training_split.py.
- Documentation ? docs/deployment_guide.md and docs/system_architecture.md.

Phase 3 verification passed 76 Python tests and the dashboard production
build. The targeted export and purge integration checks passed after adding
the final assertions. The synthetic training smoke test used 60 train,
20 validation, and 20 held-out sessions with student grouping. The Gemini
adapter was exercised with a stub HTTP response. The local Docker engine
was unavailable for PostgreSQL rehearsal.


## Phase 4 institutions, laboratories, and live monitoring

| Finding | Implementation and verification scope |
| --- | --- |
| G01 and C02 | Staff, students, and exams have explicit institution ownership. Institution administrators manage their own staff and labs. Assigned staff can share a lab and work on its examinations. Roll numbers are institution-scoped and join codes remain unique across the deployment for compatibility with existing clients. Unassigned migrated exams retain creator/admin visibility. |
| G02 and C04 | Notifications are recorded in the same transaction as their source event or force-end operation. API workers read the same committed database stream. Reconnecting dashboards present a cursor, receive bounded batches, and recheck current lab assignments. Delivery uses a 24-hour replay window and a per-institution sequence. |
| G03 | Exam listings are paged and filter by lab, status, name, or code. One grouped query calculates roster counts for the visible page. Student timelines use a timestamp/event ID cursor. CSV exports stream bounded batches. The full JSON export and individual analysis still assemble the relevant evidence in memory. |
| E04 and E05 | Alerts have stable IDs, explicit connection status, timeout handling, and a capped dashboard history. Blocked-app and website preferences apply to alert publication. Force-ending an exam can emit an end alert. Scheduled-time closure remains reflected in REST and heartbeat status. Report download errors are shown and browser object URLs are released. |
| F01, F03 and F04 | The dashboard verifies the signed-in staff identity before rendering the workspace. Lab-filtered exam tables, assignment administration, roster enrollment, and report search use shared controls. The shell uses compact surfaces, responsive navigation, and keyboard focus. |

Deployment allocates alert sequence numbers under a short institution row lock.
Each open socket polls the database through an API worker. Both tradeoffs need
measurement at target load. The execution environment had no running Docker
engine, so PostgreSQL multi-worker rehearsal, live packet recovery, and managed
lab verification remain production release gates. Larger roster payloads and
full JSON or model-analysis cost also remain part of Phase 5 qualification.

### Phase 4 files

- Database and backend ? backend/alembic/versions/005_institutions_labs.py, backend/app/main.py, backend/app/models/db_models.py, backend/app/provision.py, backend/app/repositories/exam_session_repository.py, backend/app/routers/admin.py, backend/app/routers/auth.py, backend/app/routers/events.py, backend/app/routers/exam_sessions.py, backend/app/routers/health.py, backend/app/routers/labs.py, backend/app/routers/reports.py, backend/app/routers/sessions.py, backend/app/routers/websocket.py, backend/app/schemas/exam_session.py, backend/app/services/exam_session_service.py, backend/app/services/notifications.py, backend/app/utils/security.py.
- Dashboard ? dashboard/src/App.tsx, dashboard/src/api/client.ts, dashboard/src/components/Navbar.tsx, dashboard/src/components/NotificationCenter.tsx, dashboard/src/components/Sidebar.tsx, dashboard/src/index.css, dashboard/src/pages/CreateSession.tsx, dashboard/src/pages/Labs.tsx, dashboard/src/pages/LLMReviewPage.tsx, dashboard/src/pages/Login.tsx, dashboard/src/pages/Reports.tsx, dashboard/src/pages/SessionDetails.tsx, dashboard/src/pages/SessionList.tsx, dashboard/src/pages/StudentTimeline.tsx, dashboard/src/types/index.ts.
- Verification ? tests/online_test_support.py, tests/test_audit_verification_suite.py, tests/test_lab_scope.py, tests/test_online_migration.py, tests/test_online_security.py.
- Documentation ? docs/deployment_guide.md and docs/system_architecture.md.

### Phase 4 verification

The full Python suite passed 78 tests. Integration checks covered a
populated database upgrade, duplicate roll numbers in separate institutions,
shared lab access, assignment revocation, WebSocket replay, streamed CSV,
and timeline cursors with identical observation timestamps. TypeScript and
Vite built the redesigned dashboard. The extension and Windows client retain
their existing build and API contract for this phase.

## Phase 5 qualification and release gates

The online qualification runner creates synthetic staff, labs, rosters, and
evidence in disposable databases. It starts independent API processes on
loopback. It measures ingestion, retry, heartbeat, roster, and filtered exam
list latency while staff WebSockets consume alerts. It also verifies replay
after an API restart, optional recovery after a 46-second capture interruption,
student submission, evidence counts and IDs, an ended-exam export with review
history, and backup restoration. The restored database must start an API that
passes readiness.

- G04 desktop heartbeats are jittered between 10 and 14 seconds and are
  clipped to the scheduled cutoff. The API coalesces unchanged writes for
  18 seconds on desktop and 25 seconds on the browser. Health changes write
  immediately and terminal status checks continue on every request.
- H01 fresh PostgreSQL migrations and a logical backup/restore are exercised
  on disposable PostgreSQL 15. The source and restored evidence, participation,
  audit, assessment, alert, and schema records are fingerprinted and compared.
  A rehearsal using an approved copy of the intended installation remains
  separate from the synthetic run.
- H05 the Compose service binds PostgreSQL to loopback, checks the configured
  account/database, and requires an explicit password. The API's derived
  database URL handles passwords with reserved URL characters. The backend
  dependency list includes its WebSocket runtime.
- I02 the synthetic run exercises API restart and capture freshness recovery.
  A clean managed Windows installation, real Chrome/Edge extension lifecycle,
  and a full exam at the agreed deployment load remain required.
- I01 production-model validation and calibration on representative,
  approved institutional evidence remain open. The provider adapter's
  earlier stub verification does not establish live Gemini behavior.

### Phase 5 files

- Verification — scripts/qualify_online.py, tests/test_online_capture.py,
  tests/test_online_migration.py, monitoring-agent/tests/test_online_delivery.py.
- Runtime — backend/app/config.py, backend/app/routers/events.py,
  backend/requirements.txt, docker-compose.yml, monitoring-agent/core/agent.py,
  monitoring-agent/student_app.py, monitoring-agent/student_desktop_app.py.
- Documentation — docs/deployment_guide.md and docs/system_architecture.md.

### Phase 5 measured results

| Disposable PostgreSQL 15 profile | 16 students / 4 proctors | 32 students / 6 proctors |
| --- | ---: | ---: |
| API processes / measured load duration | 2 / 55 s | 2 / 65 s |
| Reconciled events including submissions and replay probe | 768 | 1,006 |
| Measured request errors | 0 | 0 |
| Ingestion p95 | 175.52 ms | 161.18 ms |
| Staff roster p95 | 121.73 ms | 178.42 ms |
| Live alert p95 | 1,573.85 ms | 1,587.40 ms |
| Replay after restarted API was ready | 111.11 ms | 114.81 ms |
| Capture interruption detected and recovered | Passed | Passed |
| Verified database backup and restore | Passed | Passed |

The expanded run achieved 14.97 event requests per second and 95.67% of
its offered event workload. Its API restart took 10.29 seconds. Its measured
backup and restore took 3.33 seconds, and an API process passed readiness
against the restored database. Provisional smoke budgets were a 400 ms HTTP
p95, 2,500 ms live alert and replay, and at least 80% of offered event load.
These two short lab profiles establish a local baseline. Production capacity
and recovery time require a run at the intended exam size.

Regression verification passed 81 Python tests, eight browser extension tests,
the browser TypeScript build, the dashboard production build, and Windows
packaging. PyInstaller reported optional-import warnings. The Windows sandbox
stalled Python's loopback socket setup, so the regression suite used an
approved local run with its isolated test database.

## Student activity and clipboard evidence follow-up

The staff timeline displays window titles, application names, page titles and
domains in the activity column. Evidence metadata expands into labeled fields.
The page defaults to the newest observations, with category filters and stable
pagination when events share a timestamp.

Exam owners can enable clipboard text capture when creating an exam. The
Windows client retries temporarily locked clipboard reads. Plain-text excerpts
are capped at 2,000 characters, common credential patterns are masked, and
access follows exam staff permissions. Existing clipboard records retain the
metadata that was originally captured. Excerpts are available in authorized
evidence exports and stay out of alerts and review prompts.

Verification passed 83 Python tests, including evidence access, the default
metadata-only policy, credential masking, the post-exam export, locked
clipboard recovery, and timeline pagination. The dashboard production build,
browser extension build and eight extension tests, and Windows packaging
passed. A live Windows run with a paired browser and visual review of the
timeline remain open.

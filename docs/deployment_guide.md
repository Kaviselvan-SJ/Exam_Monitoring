# End-to-End System Deployment & Operation Guide

## Phase 1 online deployment

This procedure supersedes older examples that use demo accounts, automatic local databases, or anonymous API calls.

1. Set `DATABASE_URL` to the dedicated PostgreSQL database. Set `SECRET_KEY` to a unique random production secret of at least 32 characters. Configure explicit `CORS_ORIGINS` if a separate dashboard origin is required.
2. Install `backend/requirements.txt` from the repository root. It includes the data-pipeline, ML, and risk-engine dependencies. From the `backend` directory, use `python -m alembic upgrade head` before starting the API. Verify a backup before migrating an existing installation. Revision 002 preserves revision 001 tables in the PostgreSQL schema `exam_monitoring_legacy`. Manually reconcile populated legacy data or an unversioned online database in staging before deploying.
3. From `backend`, create the first administrator with `python app/provision.py admin <email> <name>`. The password prompt does not echo. Create other staff through the admin interface.
4. Provision a student with `python app/provision.py student <roll-number> <name>`. Use the same command to reset a legacy student's password. Assign each student with `python app/provision.py assign <exam-id-or-code> <roll-number>` before the exam. The current access model grants each exam to its creator and administrators.
5. Serve the dashboard, API and WebSocket upgrade under the same trusted HTTPS origin. Configure the reverse proxy's forwarded scheme and restrict which proxies the backend trusts. Use HTTP only for local testing. Check `/api/v1/ready` before accepting traffic.
6. After student sign-in, copy the browser pairing credential on the desktop readiness screen. Paste it in the extension popup and select **Pair browser**. Both clients use the hosted Render server by default. Verify the displayed student and exam before starting monitoring. Use the managed browser profile for the entire exam. The current extension can resume an active pairing after a restart in that profile.
7. After the exam ends, use **Student record** on the roster to download the individual JSON record. It includes UTC evidence timestamps, analysis when events exist, the live rule score when available, and the staff review disposition. After exporting any needed records, use **Delete Exam Session** to remove the exam's stored evidence and participation records. The audit trail records the deletion.

External review requires both `ALLOW_EXTERNAL_AI_REVIEW=true` and `GEMINI_API_KEY`. Approve the provider and the transmission of exam questions before enabling it. Previously collected clipboard text, backups, repository history, and endpoint logs require a separate approved retention decision.


This guide describes how to run and verify all components of the Academic Integrity Monitoring system.

---

## 1. Prerequisites

- Python 3.11+ (tested with Python 3.12)
- Node.js 18+ and npm
- Docker & Docker Compose, or an existing PostgreSQL installation
- Google Chrome, Microsoft Edge, or Brave Browser (for browser extension)
- Windows 10/11 (for full native Windows API agent monitoring)

---

## 2. Infrastructure Setup (PostgreSQL)

If utilizing PostgreSQL:
```powershell
docker-compose up -d
```
The current application uses the configured, migrated PostgreSQL instance. The embedded SQLite file is from the legacy workflow.

---

## 3. Backend Server

```powershell
# Navigate to repository root
cd d:\Exam_Monitoring

# Install Python requirements
pip install -r backend/requirements.txt

# Start FastAPI server
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
- Interactive API Docs: `http://127.0.0.1:8000/docs`

---

## 4. Faculty Web Dashboard

```powershell
# In a new terminal
cd d:\Exam_Monitoring\dashboard

# Install dependencies (if not already installed)
npm install

# Build production bundle
npm run build

# Start Vite dev server
npm run dev
```
- Access at: `http://localhost:5173`

For a separate Vercel dashboard deployment, set `VITE_API_BASE_URL` to the HTTPS
API base, including `/api/v1`, before building. Configure the API host to accept
WebSocket upgrades and add the dashboard's exact HTTPS origin to the backend's
`CORS_ORIGINS` list. Set `VITE_WS_BASE_URL` only if alerts use a separate base.

---

## 5. Browser Extension Setup

```powershell
# Build extension TypeScript bundle
cd d:\Exam_Monitoring\browser-extension
npm run build
```
1. Open Chrome or Edge and navigate to `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode** (toggle in upper right).
3. Click **Load unpacked**.
4. Select the `d:\Exam_Monitoring\browser-extension` folder.

---

## 6. Student Desktop Client

The student desktop application can be run directly from source or built as an executable:

### Running from source:
```powershell
cd d:\Exam_Monitoring\monitoring-agent
python student_desktop_app.py
```

### Packaging with PyInstaller:
```powershell
cd d:\Exam_Monitoring
python -m pip install -r monitoring-agent/requirements.txt pyinstaller
python -m PyInstaller StudentExamClient.spec
```
The standalone binary will be located in `dist\StudentExamClient.exe`.

---

## 7. Automated Test Suite Execution

Run the complete test suite across all subsystems:

```powershell
# Run all Python unit and integration tests from the repository root
pytest

# Run Browser Extension tests (Jest)
cd d:\Exam_Monitoring\browser-extension
npm test

# Verify Dashboard TypeScript Build
cd d:\Exam_Monitoring\dashboard
npm run build
```


## Phase 2 capture and submission

Run the database migrations through revision `003_online_capture` and deploy
the updated desktop and browser clients together. The extension requires
Chrome or Edge 120 or later for a 30-second heartbeat. Staff can inspect
desktop sensor readiness, last browser contact, and reported delivery gaps
in the roster. A paired browser is required for the healthy capture state.
Set `EXAM_WORKSPACE` on managed machines to the directory where students
work. The desktop displays the effective watched directory after launch.

Deploy the desktop and extension together with the API for durable capture.
Staff can download the student record once the exam ends. If a student device
was disconnected, check that its saved evidence has synced before finalizing a
review or treating an export as complete.


## Phase 3 evidence and review

Apply Alembic through revision `004_review_provenance` before deploying the
backend and dashboard. The browser extension and Windows client keep their
Phase 2 API contract. Legacy assessments can be viewed with the provenance
that was recorded at the time.

For external review, configure `GEMINI_MODEL` alongside the existing opt-in
and API credential. A missing or failed provider configuration uses the
local evidence assessment. New revisions show the reason under Assessment
provenance. The dashboard waits 90 seconds for analysis, generation and
storage. On HTTP 503 the backend retries the same Gemini request up to
twice, waiting about one second and then two seconds, or longer if the
provider requests it. Retries share the original 60-second network budget.
Other failures go directly to local rules. One request creates one review
revision, even when retried. If a 503 persists, wait for service recovery
and generate a new assessment. The displayed class probabilities remain
uncalibrated.

Before replacing model artifacts, run training on approved data with
separate validation and held-out evidence. Keep the resulting reports with
the artifacts. The Phase 3 synthetic smoke test wrote its models to a
temporary location. The packaged production model artifacts were retained.


## Phase 4 institution and laboratory setup

Apply Alembic through revision `005_institutions_labs` after verifying a backup.
The migration assigns existing staff, students, and exams to the `legacy`
institution. Existing exams without a lab retain creator/admin access. Review
ownership before hosting another institution. If the original database mixed
multiple institutions, reconcile those records in staging before inviting
administrators.

From the backend directory, use `python app/provision.py institution <id> <name>`
to create an institution. Use `python app/provision.py admin <email> <name> --institution <id>`
to create its administrator. That administrator can create labs and assign
staff from **Laboratories**. Provision students with
`python app/provision.py student <roll> <name> --institution <id>`. Staff can then
add them to an exam roster by roll number. Retain globally unique exam join
codes so the existing desktop and browser entry points can resolve the exam.

Use the same migrated PostgreSQL instance for every API worker. The dashboard
replays authorized alerts for up to 24 hours after interruption. Run
`python app/provision.py prune-notifications` periodically as database
maintenance to reclaim expired notification rows. Pruning leaves the source
exam evidence intact. Maintain a same-origin WebSocket upgrade at the reverse
proxy, and measure database polling and alert-sequence lock latency under
expected traffic before rollout.

## Phase 5 release qualification

Run the synthetic workload from the repository root after installing the
backend and ML dependencies. The target uses independent local API workers
and a disposable PostgreSQL database.

```powershell
python scripts/qualify_online.py --docker-postgres --students 32 --proctors 6 --workers 2 --duration 65 --event-interval 2 --recovery
```

The Docker option uses a locally cached PostgreSQL 15 Alpine image and a
random password. It starts a uniquely named loopback-only container, creates
separate source and restore databases, and removes the container when it
finishes. To use a different local PostgreSQL instance, omit the Docker flag
and set `EXAM_QUALIFICATION_POSTGRES_DSN` to a loopback database creation
role. Install matching `pg_dump` and `pg_restore` tools for this mode.
Without either choice the runner uses separate temporary SQLite databases.

The qualification thresholds default to a 400 ms HTTP p95 and a 2,500 ms
live alert and replay target. The run also checks delivery accounting, an
80% achieved workload floor, evidence export, and restoration. Treat these
thresholds as smoke-test budgets until the institution defines its release
requirements. Use `--output <file>` to retain the synthetic measurements.

Before a pilot, set peak student and proctor counts, event rate, exam duration,
ingestion and dashboard latency budgets, and acceptable observation gaps.
Repeat the workload at those settings. Verify HTTPS, forwarded headers, and
WebSocket upgrades on the staging route. On a managed Windows machine,
exercise installation, browser pairing, restarting both clients, reconnecting
through an interruption, submission, staff evidence review, export, and the
approved retention flow. Rehearse production-like restore using authorized
staging data and finish representative model evaluation and live provider
verification before enabling those capabilities.

For Compose deployment, set `POSTGRES_PASSWORD` before startup. This value
is used during initialization. Existing PostgreSQL volumes keep their
previous database credentials until they are changed in PostgreSQL.

## Timeline and clipboard evidence

Apply Alembic through revision `006_clipboard_evidence` with the backend
pointing at the intended database, then restart the backend and student
desktop app. Create an exam and select **Show copied text in staff evidence**
to enable clipboard text excerpts. The student desktop readiness screen
displays the policy before monitoring starts.

The timeline shows observed window and page titles, application and domain
names, and available clipboard excerpts directly in the activity column.

## LAN-only exams and remote staff review

Host the API, faculty dashboard, and authoritative PostgreSQL database on the
lab server. Use an internal DNS name and trusted HTTPS certificate. Serve the
dashboard build and forward `/api` requests, including WebSocket upgrades, at
that same HTTPS origin. Ensure the dashboard proxy serves the app entry point
for client routes such as `/sessions/<id>`. Stage all packages and builds before
disconnecting the WAN. Set `BACKEND_URL=https://<lab-host>/api/v1` on student
PCs, replace the single host_permissions entry in the lab extension manifest with https://<lab-host>/* before distribution, and use locally
reachable exam resources. Turn off external AI review for a LAN-only deployment.

Use a private VPN or authenticated remote-access gateway when staff need to
reach that same portal from another lab or laptop. Remote reachability requires
a working uplink and a gateway configured by the institution. The LAN portal
continues using its own database during an uplink outage. A separate
cloud-hosted copy, if adopted later, would require database replication or a
separate data migration and retention design.

After admission over the LAN, the Windows client commits captures to a
DPAPI-protected SQLite queue under the student's Windows profile. The
extension saves browser events in its managed browser profile. Both clients
retain records until the server acknowledges the event ID. The browser can
redirect restricted sites during a network interruption. After local submission,
stop browser monitoring to end browser capture promptly if the server cannot
send a terminal heartbeat.

Leave the desktop app and browser running while a queue is waiting to sync.
Reopening the desktop app or managed browser profile restarts upload of saved
records. To keep Windows delivery running independently of the exam window,
deploy the current executable with an at-logon task that runs
`StudentExamClient.exe --sync-only` under the same Windows user who ran the
exam. DPAPI ties saved desktop evidence to that user. Do not reset the
Windows or browser profile while records are pending.

Capture credentials permit upload for seven days after the scheduled exam end.
The server accepts in-window records after submission or exam closure and
deduplicates retries. It rejects timestamps outside the admitted window,
including times after a recorded force-end or submission. Rejected rows stay
on the student device and require staff follow-up. If a device cannot reach the
LAN server, live staff alerts for its activity arrive only after delivery
resumes. The roster shows capture failures and the most recently reported queue
counts. Missing sensors, machine downtime, local storage failure or profile
loss can prevent evidence from being recorded.

Before a pilot, disconnect the WAN with both clients on the wired LAN and verify
staff alerts and exports. Then interrupt a student's LAN connection, record
desktop and browser activity, restore access after the cutoff, and check that
each accepted event appears once with its original timestamp. Repeat with
desktop and browser restarts, an offline submission, and a dashboard reload.
Clipboard text is capped at 2,000 characters and common credential patterns
are masked. Authorized staff can see the stored excerpts in the timeline
and evidence exports. Notifications and review prompts omit the excerpts.
Behavioral scoring uses clipboard metadata. Existing events that stored only length and format have no text
to display. Test with harmless plain text and allow the updated clipboard
value to remain available long enough for the Windows monitor to read it.

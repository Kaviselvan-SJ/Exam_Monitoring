# Exam Monitoring

Exam Monitoring helps faculty review activity during authorized programming exams. Students join through a Windows client and pair a Chrome or Edge extension. Faculty can follow live alerts, inspect a student's timeline, record a review decision, and export evidence. A risk score flags activity for human review. It cannot establish misconduct on its own.

[Staff sign-in](https://exam-monitoring-cse.vercel.app/login) · [Administrator sign-in](https://exam-monitoring-cse.vercel.app/admin) · [API readiness](https://exam-monitoring-api.onrender.com/api/v1/ready) · [Deployment guide](docs/deployment_guide.md)

## Run a three-laptop test

Use one laptop for the faculty dashboard and two Windows laptops for students. For three simultaneous students, run a third student client on the faculty laptop in a separate Windows user session. Each student needs a distinct account. The hosted setup works across different networks.

### Faculty

1. Check that the [Render API](https://exam-monitoring-api.onrender.com/api/v1/ready) returns `{"status":"ready"}`. The first sign-in after an idle period may take up to two minutes.
2. Confirm that each student has an account in the same institution as the exam. An administrator can [provision accounts](#provision-accounts) against the database used by the deployment.
3. Sign in to the dashboard, choose **Create exam**, select the appropriate lab, and set a start and end time in India Standard Time. For a test, use **ALERT_ONLY** and leave clipboard text capture off.
4. Open the exam. Under **Assign a provisioned student**, enter each roll number and select **Add to roster**. This assigns an existing account to the exam.
5. Give each participant the [Windows test kit](#build-the-windows-test-kit), the shared exam code, and their own login details. Explain the monitoring policy and obtain consent before pairing.

### Students

Extract the entire ZIP. Open `chrome://extensions` or `edge://extensions`, enable **Developer mode**, select **Load unpacked**, and choose the extracted `BrowserExtension` folder containing `manifest.json`. Keep that folder in place while the extension is installed.

The Windows client and browser extension connect to the hosted exam server automatically.

1. During the exam window, open `StudentExamClient.exe`. Enter your exam code, roll number, name, and password.
2. On the readiness screen, review the restrictions and clipboard policy. Select **Copy browser pairing credential**. Keep this credential private.
3. Open the extension, paste the credential, and select **Pair browser**. **Browser monitoring begins when pairing succeeds.**
4. Return to the desktop client and select **Launch Monitored Examination Session**. Edit a test file in the displayed workspace and visit a harmless test page.
5. Submit from the desktop client. Disconnect the browser after submission and keep both clients open until pending records have synced.

### Verify the result

Check the roster for each student's desktop and browser status. Confirm that the file edit and page visit appear under the correct roll number. After everyone submits, end the exam and download each **Student record**. Check pending and rejected event counts before relying on the export.

| Symptom | What to check |
| --- | --- |
| Student cannot join | Verify the exam window, code, institution, account password, and roster assignment. |
| Browser pairing fails | Check the network, server readiness and pairing credential from the current sign-in. |
| File events are missing | Edit a file inside the watched folder. The default is `%LOCALAPPDATA%\ExamMonitoring\workspace`. Set `EXAM_WORKSPACE` before launching to change it. |
| Dashboard loads but sign-in fails | Check API readiness, the selected staff or admin portal, and the [deployment settings](#hosted-configuration). |

## Build the Windows test kit

On a Windows build machine, use Python 3.12, Node.js 20, and npm. Run the following PowerShell commands from the repository root. The resulting ZIP contains the executable and the unpacked extension. Students can use it without installing Python or Node.js.

```powershell
python -m pip install -r monitoring-agent/requirements.txt pyinstaller
python -m PyInstaller StudentExamClient.spec
npm --prefix browser-extension ci
npm --prefix browser-extension run build

$kit = New-Item -ItemType Directory -Path "build/kit-$([guid]::NewGuid())"
$extension = New-Item -ItemType Directory -Path "$kit/BrowserExtension"
Copy-Item dist/StudentExamClient.exe $kit
Copy-Item browser-extension/manifest.json $extension
Copy-Item browser-extension/src,browser-extension/dist $extension -Recurse
Compress-Archive -Path "$kit/*" -DestinationPath dist/Exam-Monitoring-Windows-Test-Kit.zip -Force
```

Share `dist/Exam-Monitoring-Windows-Test-Kit.zip` with the testers. Send individual credentials separately.

## Local development

Use a dedicated PostgreSQL database. The example below starts PostgreSQL 15 through Docker Compose on the loopback interface. Run it from the repository root in PowerShell with Docker running. Use a fresh password for a new database or the existing password for an initialized Compose volume.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt -r monitoring-agent/requirements.txt
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'PostgreSQL password' -AsSecureString)).Password
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up -d --wait
Set-Location backend
python -m alembic upgrade head
```

The API uses `DATABASE_URL` when set. For the local Compose example, leave it unset and keep the same terminal open so the backend and provisioning commands use the same settings.

### Provision accounts

Run these commands from `backend/` against the intended database. Each command prompts for a password of at least 12 characters. Use unique test roll numbers. **Running the student command for an existing roll number resets that account's password.**

```powershell
python app/provision.py admin admin@example.invalid "Test Administrator"
python app/provision.py student TEST01 "Test Student One"
python app/provision.py student TEST02 "Test Student Two"
```

These commands default to the `legacy` institution. For another institution, append `--institution <id>` to each command. See the [institution and lab setup guide](docs/deployment_guide.md#phase-4-institution-and-laboratory-setup).

### Start the API and dashboard

From the configured backend terminal, run the API.

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal at the repository root, start the dashboard.

```powershell
npm --prefix dashboard ci
npm --prefix dashboard run dev
```

Open the [local administrator portal](http://localhost:5173/admin) or [interactive API documentation](http://127.0.0.1:8000/docs). Vite forwards API and WebSocket traffic to port 8000. For a single-machine test, set BACKEND_URL=http://127.0.0.1:8000/api/v1 before launching the desktop client. In a development copy of the extension, replace the single host_permissions entry in manifest.json with http://127.0.0.1:8000/* and reload it. Remote clients require HTTPS.

## Hosted configuration

| Service | Setting | Value |
| --- | --- | --- |
| Vercel | Project root | `dashboard` |
| Vercel | `VITE_API_BASE_URL` | `https://exam-monitoring-api.onrender.com/api/v1` |
| Vercel | `VITE_WS_BASE_URL` | Optional. Defaults to the API address with the WebSocket scheme. |
| Render | `CORS_ORIGINS` | `["https://exam-monitoring-cse.vercel.app"]` |
| Render | `DATABASE_URL` | PostgreSQL connection URL for the deployed database |
| Render | `SECRET_KEY` | Stable random secret of at least 32 characters, shared by all API workers |

Keep database credentials and signing secrets on the backend. After editing Vite variables, rebuild and redeploy the dashboard. The backend needs access to the repository's sibling pipeline, ML, and risk engine directories. Apply migrations before starting the API. See the [deployment guide](docs/deployment_guide.md) for backup, recovery, and LAN setup.

## What the system records

- The Windows agent observes process activity, active window titles, file changes in the exam workspace, and clipboard changes. It excludes raw keystrokes, webcam footage, microphone audio, and continuous screenshots.
- Clipboard capture defaults to metadata. With text capture enabled, authorized staff can review excerpts of up to 2,000 characters and the Windows clipboard owner app when available. The desktop readiness screen displays the exam policy.
- Each new assessment compares code excerpts locally against the question and optional reference. Up to five examples link to the timeline. A recent window or domain within 15 seconds is context only. Clipboard managers can own copied text. Confirm permitted resources and submitted work before making a decision. External review receives derived operations and source categories without the excerpt, owner name or domain from this comparison.
- The paired extension records domains, page titles, supported search queries, AI tool visits, and restricted-site events. Use a dedicated browser profile for testing.
- Both clients queue events locally during interruptions and retry delivery. The API uses event IDs to deduplicate retries. External AI review requires explicit backend configuration.

## Reviewing code and live scores

- The roster displays **No evidence** until behavioral events arrive. A measured zero means no live rule contributed. Live rules use search frequency, recognized AI navigation, blocked incidents, and clipboard activity. Repeated detections for one process incident count once. A category has diminishing returns. The points indicate faculty review priority. They are not calibrated probabilities.
- A text change of at least 120 characters or a code-like excerpt can be correlated with a preceding search or AI visit within 60 seconds and a following workspace change within 30 seconds. The Windows client observes clipboard changes and file metadata. It cannot establish that a paste occurred or read submitted code.
- To check exact matches, enable **Show copied text in staff evidence** when creating the exam. Analysis, reports and newly generated reviews compare complete code-like excerpts of at least 32 characters across distinct students in that exam. In the review page, **Compare with reference code** also accepts a faculty solution up to 2,000 characters. Use the separate reference field, since the exam question may be sent to an external provider.
- Matching normalizes line endings and trims outer whitespace. Truncated and credential-redacted excerpts are excluded. The reference is used only for the requested revision and is neither saved nor sent to Gemini. External review receives counts, rule findings and selected event metadata. Staff should verify the corresponding timeline, allowed templates and actual submission. Common starter code can match.
- Open **Assessment provenance** to distinguish a local rules review from Gemini. Generate a new assessment to include newly uploaded evidence. Historic revisions remain unchanged.

## Machine learning model

The API uses a **100-tree Random Forest** to classify session patterns as `NORMAL`, `NORMAL_WITH_REFERENCE`, `SUSPICIOUS`, or `AI_ASSISTED`. Each tree votes through its class probabilities, which the forest averages. The same saved model and feature values give the same prediction. Random sampling happens during training with a fixed seed.

The six inputs are window switch count, search count, distinct domain count, recognized AI site visit count, clipboard change count, and mean time from a preceding search to a clipboard change. These are behavioral signals. A visit to an AI site alone cannot establish how a student used it. The model excludes student IDs, session IDs, clipboard text, and search text.

The analysis page presents one faculty review priority out of 100. The higher of the activity rule score and the weighted model and indicator score determines priority. A restricted incident or an exact code match sets a minimum of 70. The roster shows only live rules. The analysis and report use the full captured history. A saved assessment is a snapshot.

- The classifier contributes up to 50 points from its combined SUSPICIOUS and AI_ASSISTED class weights. The top label describes the six inputs, which exclude restricted processes and code contents.
- Isolation Forest contributes up to 25 points. Only the part above its fitted cutoff counts, scaled by the distance between that cutoff and 1. The model uses synthetic examples. An outlier can reflect ordinary activity.
- Indicators contribute up to 25 points. The app groups same-name restricted processes in 30-second intervals and retains all supporting events. The switching rule needs at least 15 changes between known applications in a rolling minute. The classifier still uses the original window-title feature to match training.
- These are heuristic thresholds for review. Verify the timeline, allowed tools and recording gaps before a faculty decision. Reopen analysis to recompute older sessions. Previously stored live scores and review revisions are unchanged.

### Synthetic benchmark

The [benchmark generator](ml/src/benchmark.py) creates partial sessions with missing events, background searches and copies, and occasional incidental AI site visits. It removes simulated paste events and page durations because the current clients do not measure them. The 1,200 sessions span 666 synthetic student IDs. Each ID belongs to one partition only.

Training used 716 sessions. Validation on 242 sessions selected Random Forest over logistic regression and XGBoost by macro precision, with macro F1 as the tie-breaker. The following results use the remaining 242 sessions.

| Classifier | Correct predictions | Accuracy | Macro F1 |
| --- | ---: | ---: | ---: |
| Always predict the most common training label | 97 / 242 | 40.1% | — |
| Previous logistic regression (commit `5a532d6`) | 113 / 242 | 46.7% | 0.338 |
| Current Random Forest | 235 / 242 | 97.1% | 0.975 |

Of the seven mistakes, one ordinary session was labeled suspicious, five reference sessions were labeled normal, and one AI-assisted session was labeled normal. The benchmark tests recognition of scripted patterns from the same generator. **Accuracy on real exams is unknown.** Establish that separately using independently reviewed, consented sessions from unseen students and exams. [Full metrics and confusion matrices](ml/reports/metrics.json)

### Reproduce the benchmark

From the repository root, use Python 3.12 with the backend requirements installed. These commands write to `build/ml` so you can compare the new results with the packaged model.

```powershell
python ml/src/benchmark.py --seed 2026 --count 1200 --output build/ml/paired.csv
python ml/src/train.py --online --data-path build/ml/paired.csv --model-dir build/ml/models --report-dir build/ml/reports
python ml/src/inference.py --model-dir build/ml/models --data-path build/ml/paired.csv --session-id SYN-SES-0001
python risk_engine/src/cli.py --model-dir build/ml/models --data-path build/ml/paired.csv --session-id SYN-SES-0001
```

The inference command shows the model's standalone output. The risk engine command includes the dashboard's rule weighting. See [model files and training details](ml/README.md).

## Architecture

```mermaid
flowchart LR
    Windows[Windows client] -->|HTTPS| API[FastAPI]
    Browser[Browser extension] -->|HTTPS| API
    API <--> DB[(PostgreSQL)]
    API --> Features[Feature extraction]
    Features --> Models[ML inference]
    Models --> Risk[Risk scoring]
    Risk --> API
    API <-->|REST and WebSocket| Dashboard[Faculty dashboard]
```

The [API event schema](backend/app/schemas/event.py) defines the event envelope. For example, a browser visit can produce the following record.

```json
{
  "event_id": "cad46bfc-f6cd-4be5-822a-735ed4c797bc",
  "timestamp": "2026-08-20T10:15:00Z",
  "student_id": "STUDENT-001",
  "session_id": "SESS-example",
  "event_type": "DOMAIN_VISIT",
  "source": "browser_extension",
  "data": {
    "domain": "example.org",
    "title": "Example Domain",
    "is_ai_tool": false
  }
}
```

## Run checks

From the repository root, activate the Python environment and install the npm dependencies for both projects as shown above. The Python suite uses a temporary SQLite database. The final command runs a synthetic multi-worker recovery test.

```powershell
python -m pytest -q
npm --prefix browser-extension test -- --runInBand
npm --prefix browser-extension run build
npm --prefix dashboard run build
python scripts/qualify_online.py --students 8 --proctors 3 --workers 2 --duration 55 --event-interval 2 --recovery
```

For PostgreSQL qualification, see [release qualification](docs/deployment_guide.md#phase-5-release-qualification).

## Repository map

| Directory | Responsibility |
| --- | --- |
| [dashboard](dashboard/) | React and Vite faculty portal |
| [backend](backend/) | FastAPI routes, account provisioning, database migrations, and alerts |
| [monitoring-agent](monitoring-agent/) | Windows client, sensors, and offline delivery |
| [browser-extension](browser-extension/) | Chrome and Edge extension |
| [data-generator](data-generator/) and [data-pipeline](data-pipeline/) | Synthetic sessions, cleaning, and feature extraction |
| [ml](ml/) and [risk_engine](risk_engine/) | Model training, inference, scoring, and explanations |
| [tests](tests/) and [scripts](scripts/) | Integration tests and workload qualification |
| [docs](docs/) | Architecture, API reference, and deployment procedures |

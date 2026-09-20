# End-to-End System Deployment & Operation Guide

This guide describes how to run and verify all components of the Academic Integrity Monitoring system.

---

## 1. Prerequisites

- Python 3.10+ (tested with Python 3.12)
- Node.js 18+ and npm
- Docker & Docker Compose (optional for PostgreSQL; system defaults to SQLite if Postgres is unavailable)
- Google Chrome, Microsoft Edge, or Brave Browser (for browser extension)
- Windows 10/11 (for full native Windows API agent monitoring)

---

## 2. Infrastructure Setup (PostgreSQL)

If utilizing PostgreSQL:
```powershell
docker-compose up -d
```
Alternatively, the backend automatically falls back to the embedded SQLite database (`backend/app/exam_monitoring.db`) without requiring any container setup.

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
- Default faculty login credentials:
  - **Email**: `faculty@institution.edu`
  - **Password**: `FacultyPass123!`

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
cd d:\Exam_Monitoring\monitoring-agent
pyinstaller StudentExamClient.spec
```
The standalone binary will be located in `monitoring-agent\dist\StudentExamClient.exe`.

---

## 7. Automated Test Suite Execution

Run the complete test suite across all subsystems:

```powershell
# Run all Python tests (51 unit & integration tests)
pytest

# Run Browser Extension tests (Jest)
cd d:\Exam_Monitoring\browser-extension
npm test

# Verify Dashboard TypeScript Build
cd d:\Exam_Monitoring\dashboard
npm run build
```

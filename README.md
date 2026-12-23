# AI-Assisted Academic Cheating Detection Through Behavioral Activity Monitoring

A consent-based academic integrity monitoring system that analyzes behavioral signals during authorized programming or examination sessions and produces a risk score indicating whether a session warrants faculty review.

---

## 🔒 Privacy & Ethical Guidelines

This system is **NOT** a keylogger, spyware, or invasive surveillance system.

### Explicitly Excluded Signal Sources:
- No keylogger or raw keystroke monitoring
- No webcam or video capture
- No microphone or audio recording
- No continuous screenshot capture
- No personal messages or file contents outside specified exam workspace
- No sensitive personal information or passwords
- Clipboard capture defaults to copy/paste metadata. An exam can opt in to text excerpts of up to 2,000 characters, as shown on the student readiness screen.

---

## 🏗️ High-Level Architecture

```
Student Windows Machine
        |
        v
Monitoring Agent
        |
        +-- Process Monitor
        +-- Active Window Monitor
        +-- File Monitor
        +-- Clipboard Monitor
        +-- Browser Extension
        |
        v
Event Collection Layer
        |
        v
Raw JSONL Logs
        |
        v
FastAPI Backend
        |
        v
PostgreSQL
        |
        v
Data Cleaning / Feature Engineering
        |
        v
ML Detection
        |
        v
Risk Scoring Engine
        |
        v
React Faculty Dashboard
```

---

## 📋 Unified Event Schema

Every collected event adheres strictly to the standardized schema:

```json
{
  "event_id": "UUID v4",
  "timestamp": "ISO 8601 UTC timestamp string",
  "student_id": "string",
  "session_id": "string",
  "event_type": "string (e.g., process_start, window_change, file_modify, clipboard_event, browser_navigation)",
  "source": "string (monitoring_agent | browser_extension)",
  "data": { ... }
}
```

---

## 📁 Repository Structure

```
academic-cheating-detection/
│
├── monitoring-agent/      # Windows system signal collector (Python, psutil, pywin32, watchdog)
├── browser-extension/     # Browser signal collector (TypeScript/JS Chrome/Edge Extension APIs)
├── backend/               # Ingestion API & management (FastAPI, SQLAlchemy/PostgreSQL, Pydantic)
├── data-pipeline/         # Data cleaning & feature engineering pipeline (Pandas, NumPy)
├── ml/                    # Anomaly detection & risk scoring models (Scikit-learn, XGBoost)
├── dashboard/             # Faculty review & session analytics interface (React, Vite, Recharts)
├── data/                  # Standard data directories for raw JSONL, cleaned data, features
│   ├── raw/
│   ├── cleaned/
│   └── features/
├── tests/                 # End-to-end and integration tests
├── docs/                  # System documentation & API specifications
├── docker-compose.yml     # Infrastructure services configuration
└── README.md
```

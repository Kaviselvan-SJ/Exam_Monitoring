# Windows Monitoring Agent & Event Pipeline (Modules 1 & 2)

A standalone Python monitoring agent and event collection pipeline running on Windows. Captures OS-level behavioral activity metadata during examination sessions, validates events against standardized schemas, collects real-time event metrics, and appends valid events to JSONL storage without silent data loss.

---

## 🏗️ Pipeline Architecture

```
Monitors (Process, Window, File, Clipboard)
   |
   v
TelemetryEvent (Raw Payload)
   |
   v
Event Validator (Pydantic, ISO 8601 UTC timestamp check, ID uniqueness check)
   |
   +---> [Invalid / Failed Events Log (data/raw/failed_events.jsonl)]
   |
   v
Event Queue & Bus (Thread-Safe Queue)
   |
   +---> Real-Time Statistics Tracker (Total, Per-Type, Per-Source, Per-Minute)
   |
   v
Raw JSONL Logger (data/raw/session_events.jsonl)
```

---

## 🔒 Privacy Principles

- **No** keyloggers or keystroke logging
- **No** webcam or microphone recording
- **No** continuous screenshots
- **No** file content inspection or storage
- **No** raw clipboard text or sensitive content stored
- **No** command-line arguments captured

---

## 📦 Dependencies

- Python 3.9+
- `psutil` (Process enumeration and start/stop detection)
- `pywin32` (Windows API access for foreground window and clipboard)
- `watchdog` (Filesystem activity monitoring inside workspace)
- `pydantic` (Data schema validation and JSON serialization)
- `pytest` (Unit testing framework)

---

## ⚙️ Installation

1. Navigate to the `monitoring-agent` directory:
   ```powershell
   cd monitoring-agent
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## 🚀 How to Run

Run the agent with default configuration (`config/config.json`):
```powershell
python main.py
```

Run with custom configuration and verbose debug logging:
```powershell
python main.py --config config/config.json --verbose
```

Stop the agent gracefully at any time by pressing `Ctrl+C`.

---

## 📊 Real-Time Event Statistics

The agent automatically tracks metrics throughout the examination session:
- **Total Events**: Total valid events ingested
- **Invalid Events Count**: Total malformed or rejected events
- **Events Per Minute**: Rolling 60-second throughput counter
- **Events Per Type**: Breakdown counter map by `event_type` (`PROCESS_START`, `WINDOW_ACTIVE`, `FILE_CREATE`, `CLIPBOARD_COPY`, etc.)
- **Events Per Source**: Breakdown counter map by signal source (`process_monitor`, `window_monitor`, `file_monitor`, `clipboard_monitor`)

---

## 📜 Example Log Output

### 1. Valid Telemetry Event (`data/raw/session_events.jsonl`)
```json
{"event_id":"EVT-a1b2c3d4e5f6","timestamp":"2026-08-20T15:45:00.123456+00:00","student_id":"STUDENT-001","session_id":"SESSION-001","event_type":"PROCESS_START","source":"process_monitor","data":{"process_name":"notepad.exe","pid":12345}}
```

### 2. Invalid / Failed Event Record (`data/raw/failed_events.jsonl`)
```json
{"failed_at":"2026-08-20T15:45:01.000000+00:00","errors":["Missing required field: 'timestamp'"],"raw_data":{"event_id":"EVT-BAD","student_id":"STUDENT-001"}}
```

---

## 🧪 Testing

### Automated Unit Tests
Run `pytest` from the `monitoring-agent` folder:
```powershell
python -m pytest tests/ -v
```

### Manual Testing Procedure
1. Start the agent:
   ```powershell
   python main.py
   ```
2. Open a text editor (e.g. `notepad.exe`).
3. Focus back and forth between Notepad and your Browser/IDE.
4. Save a new file `test_solution.py` inside `data/exam_workspace`.
5. Copy a block of text to your clipboard (`Ctrl+C`).
6. Terminate the agent with `Ctrl+C`.
7. Open `data/raw/session_events.jsonl` and verify clean event records.

---

## 🪟 Known Windows Limitations

1. **UAC / Elevated Process Privilege Restrictions**: If an application runs with Administrator privileges while the monitoring agent runs under standard user credentials, `GetWindowText` or `psutil` process details for elevated windows may return `"unknown"` or generic titles due to Windows OS UIPI security isolation.
2. **Locked Clipboard Handle**: Other applications locking the clipboard momentarily may cause a temporary `OpenClipboard` failure; the Clipboard Monitor handles this gracefully with retry mechanisms.
3. **Watchdog Polling vs Directory Watchers**: Watchdog uses Windows ReadDirectoryChangesW; rapid batch directory file operations may generate multiple transient `FILE_MODIFY` events.

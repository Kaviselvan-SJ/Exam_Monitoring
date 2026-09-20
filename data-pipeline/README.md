# Module 5: Data Processing and Feature Engineering Pipeline

A Python data pipeline built with `pandas` and `pyarrow` that ingests raw telemetry logs, validates and cleans event streams, sessionizes behavioral sequences, and extracts machine-learning-ready session feature matrices.

---

## 🏗️ Pipeline Architecture

```
Raw Telemetry Logs (data/raw/raw_events.jsonl)
        │
        ▼ (ingestion.py)
   Raw JSONL Records
        │
        ▼ (validation.py)
   Schema & Event Type Validation
        │
        ▼ (cleaning.py)
   Timestamp Normalization (ISO 8601 UTC) & Deduplication
        │
        ▼
   Cleaned Parquet Dataset (data/cleaned/clean_events.parquet)
        │
        ▼ (sessionization.py)
   Chronological Session Grouping
        │
        ▼ (features.py)
   Behavioral Signal Feature Extraction
        │
        ▼
   ML Feature Dataset (data/features/session_features.csv)
```

---

## ⚙️ Installation & Running

1. Navigate to the root directory:
   ```powershell
   cd d:\Exam_Monitoring
   ```
2. Install pipeline dependencies:
   ```powershell
   pip install -r data-pipeline/requirements.txt
   ```
3. Run the data processing pipeline:
   ```powershell
   python data-pipeline/src/pipeline.py --raw-input data/raw --clean-output data/cleaned/clean_events.parquet --feature-output data/features/session_features.csv
   ```

---

## 🧪 Running Automated Tests

Run `pytest` on `data-pipeline/tests/`:
```powershell
python -m pytest data-pipeline/tests/ -v
```

---

## 📖 Complete Behavioral Feature Dictionary

The pipeline extracts **20 quantitative behavioral features** for each examination session (`session_id`):

### 1. Application Monitoring Features
- **`process_start_count`**: Total count of application process launch events (`PROCESS_START`).
- **`process_stop_count`**: Total count of application process termination events (`PROCESS_STOP`).
- **`unique_app_count`**: Count of distinct applications executed during the session.
- **`context_switch_count`**: Total number of focus switches between active application windows (`WINDOW_ACTIVE` transitions).

### 2. Browser & Search Activity Features
- **`search_count`**: Total count of web search query actions detected.
- **`external_site_count`**: Count of unique non-examination web domains accessed during the session.
- **`external_site_duration`**: Estimated aggregate duration (in seconds) spent viewing non-exam websites.

### 3. Clipboard Activity Features
- **`copy_count`**: Total count of clipboard copy events (`CLIPBOARD_COPY`).
- **`paste_count`**: Total count of clipboard paste events (`CLIPBOARD_PASTE`).
- **`copy_paste_ratio`**: Ratio of paste events to copy events (`paste_count / (copy_count + 1e-5)`).
- **`rapid_copy_paste_count`**: Count of paste events that occurred within **< 3.0 seconds** of a copy event.

### 4. Workspace File Activity Features
- **`file_create_count`**: Total count of file creation events inside the exam workspace.
- **`file_modify_count`**: Total count of file modification events inside the exam workspace.
- **`file_delete_count`**: Total count of file deletion events inside the exam workspace.
- **`file_rename_count`**: Total count of file renaming events inside the exam workspace.

### 5. Session Timing Features
- **`session_duration`**: Total elapsed session time in seconds (from first to last event).
- **`active_time`**: Total active session duration in seconds (excluding idle gaps > 30 seconds).
- **`idle_time`**: Calculated inactive session time in seconds (`session_duration - active_time`).
- **`average_event_interval`**: Mean time interval (in seconds) between consecutive telemetry events.

### 6. Sequential Pattern Features
- **`search_to_copy_time`**: Average elapsed time (seconds) between a search event and a subsequent copy action.
- **`copy_to_paste_time`**: Average elapsed time (seconds) between a copy action and a subsequent paste action.
- **`paste_to_file_modify_time`**: Average elapsed time (seconds) between a paste action and subsequent workspace file modification.
- **`suspicious_sequence_count`**: Occurrences of the full sequence chain (**Search ➔ Copy ➔ Paste ➔ File Modify**) completing within **< 30.0 seconds**.

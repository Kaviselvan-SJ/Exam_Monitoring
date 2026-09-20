# Module 6: Experimental Dataset Generation Pipeline

A controlled, reproducible synthetic behavioral session generator for training and evaluating academic integrity detection models.

---

## 🎯 Purpose & Methodology

Due to privacy restrictions and scarcity of ground-truth labeled cheating telemetry during live examinations, this module provides a **reproducible synthetic data generation engine**.

It simulates realistic, timestamped behavioral event streams across **4 distinct session classes**:

1. **`NORMAL`**:
   - Focus: Continuous development in VS Code / PyCharm IDE.
   - Signals: High `FILE_MODIFY` frequency, low context switching, minimal external site browsing, zero/low copy-paste.
2. **`NORMAL_WITH_REFERENCE`**:
   - Focus: IDE development with legitimate documentation reference (Python Docs, StackOverflow).
   - Signals: Moderate window switching, search queries, documentation reading duration, occasional snippet copies.
3. **`SUSPICIOUS`**:
   - Focus: Searching for full exam question solutions online.
   - Signals: Rapid context switching, frequent search queries, solution copying, rapid paste (< 3s) into IDE, immediate file modification.
4. **`AI_ASSISTED`**:
   - Focus: Using web AI coding tools (ChatGPT, Claude, Copilot Chat, Perplexity).
   - Signals: AI domain visits, AI prompt interaction, copying generated code blocks, focus switch to IDE, pasting code, immediate file modification.

> [!NOTE]
> Synthetic labels represent heuristic behavioral templates designed for machine learning baseline training and benchmark evaluation.

---

## 🏗️ Output Architecture

```
data/
├── synthetic/
│   ├── raw/
│   │   └── raw_events.jsonl           # Combined raw telemetry JSONL log stream
│   ├── cleaned/
│   │   └── clean_events.parquet       # Cleaned, schema-validated Parquet dataset
│   └── labeled/
│       └── labeled_sessions.csv       # Metadata mapping session_id -> label
└── features/
    └── synthetic_session_features.csv # 20 quantitative features + target label CSV (ML-Ready)
```

---

## ⚙️ Running Dataset Generator CLI

Run the CLI runner from the project root:

```powershell
python data-generator/src/cli.py --seed 42 --num-sessions 100
```

### Options:
- `--seed`: Integer seed for random number generator reproducibility (Default: `42`).
- `--num-sessions`: Total sessions to generate (Default: `100`).
- `--output-dir`: Output directory for synthetic dataset (Default: `data/synthetic`).
- `--feature-output`: Output file path for ML-ready labeled session feature matrix (Default: `data/features/synthetic_session_features.csv`).

---

## 🧪 Running Automated Tests

Run pytest on `data-generator/tests/`:

```powershell
python -m pytest data-generator/tests/ -v
```

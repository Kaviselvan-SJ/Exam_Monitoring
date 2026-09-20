# Module 8: Interpretable Risk Scoring Engine

Converts Machine Learning model outputs and quantitative behavioral signals into an **interpretable, transparent session risk score** with structured indicators and plain-language proctor explanations.

---

## ⚖️ Ethics & Proctor Review Disclaimer

> [!IMPORTANT]
> **Risk Score is a Review Signal, NOT Proof of Cheating**:
> This risk scoring engine is strictly designed as an automated **decision-support signal** to assist human instructors and proctors during manual session audits. System scores must **NEVER** be used to automatically penalize, fail, or accuse students of academic dishonesty without independent manual verification by authorized faculty.

---

## 🎯 Configurable Thresholds Specification (`schemas.ScoringConfig`)

All indicator thresholds and risk level boundaries are fully configurable:

```python
from schemas import ScoringConfig

config = ScoringConfig(
    rapid_copy_paste_threshold=3,       # Rapid copy-paste count threshold
    frequent_search_threshold=5,         # External web search count threshold
    context_switch_threshold=15,        # Application window switch count threshold
    ai_site_count_threshold=1,          # AI tool site visit threshold
    paste_to_file_modify_speed_sec=3.0  # Gap between paste & modify (seconds)
)
```

---

## 📊 Risk Level Boundaries

- **`LOW`** (`0.00` – `0.39`): Normal session — No review required.
- **`MEDIUM`** (`0.40` – `0.64`): Standard session — Routine audit if flagged.
- **`HIGH`** (`0.65` – `0.84`): Elevated signals — Recommended for manual proctor inspection.
- **`REVIEW`** (`0.85` – `1.00`): High priority — Recommended for manual session recording & timeline review.

---

## 📄 Standard Output Schema Example

```json
{
  "session_id": "SYN-SES-0003",
  "student_id": "STU-SYN-795",
  "risk_score": 0.78,
  "risk_level": "REVIEW",
  "ml_predicted_label": "AI_ASSISTED",
  "indicators": [
    {
      "type": "AI_SITE_INTERACTION",
      "severity": "HIGH",
      "description": "Interaction with AI tools detected (external site count: 1)."
    },
    {
      "type": "RAPID_COPY_PASTE",
      "severity": "HIGH",
      "description": "Detected 5 rapid copy-to-paste actions (< 3s gap)."
    }
  ],
  "explanation": "Session flagged for 'REVIEW' (Risk Score: 0.78, ML Classification: 'AI_ASSISTED'). Critical high-severity indicators detected: [AI_SITE_INTERACTION, RAPID_COPY_PASTE]. Details: Interaction with AI tools detected (external site count: 1). Detected 5 rapid copy-to-paste actions (< 3s gap). NOTE: This score is an automated decision-support review signal. It is intended to assist manual proctor inspection and does NOT constitute proof of academic dishonesty.",
  "disclaimer": "Risk score is an automated decision-support signal for instructor review, not proof of academic dishonesty."
}
```

---

## 💻 CLI Usage

Score any session feature vector in real-time:

```powershell
python risk_engine/src/cli.py --data-path data/features/synthetic_session_features.csv --session-id SYN-SES-0003
```

---

## 🧪 Running Unit Tests

Run unit tests across `risk_engine/tests/`:

```powershell
python -m pytest risk_engine/tests/ -v
```

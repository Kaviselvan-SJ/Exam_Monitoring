import json
import os
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple
import pandas as pd

from profiles import (
    generate_normal_session,
    generate_normal_with_reference_session,
    generate_suspicious_session,
    generate_ai_assisted_session,
)


class SyntheticDataGenerator:
    """Reproducible synthetic behavioral session dataset generator."""

    def __init__(
        self,
        seed: int = 42,
        num_sessions: int = 100,
        distribution: Dict[str, float] = None,
    ):
        self.seed = seed
        self.num_sessions = num_sessions
        self.distribution = distribution or {
            "NORMAL": 0.40,
            "NORMAL_WITH_REFERENCE": 0.30,
            "SUSPICIOUS": 0.15,
            "AI_ASSISTED": 0.15,
        }
        self.rng = random.Random(self.seed)

    def _determine_session_labels(self) -> List[str]:
        """Compute exact label distribution count based on proportions."""
        labels = []
        remaining = self.num_sessions
        
        items = list(self.distribution.items())
        for idx, (label, prop) in enumerate(items):
            if idx == len(items) - 1:
                count = remaining
            else:
                count = int(round(self.num_sessions * prop))
                remaining -= count
            labels.extend([label] * count)
        
        self.rng.shuffle(labels)
        return labels

    def generate_dataset(
        self,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Generate synthetic session events and labeled metadata.
        
        Returns:
            Tuple of (all_raw_events_list, labeled_sessions_list)
        """
        labels = self._determine_session_labels()
        all_events = []
        labeled_sessions = []
        
        base_start_time = datetime(2026, 8, 22, 9, 0, 0, tzinfo=timezone.utc)

        for i, label in enumerate(labels):
            session_id = f"SYN-SES-{i+1:04d}"
            student_id = f"STU-SYN-{self.rng.randint(100, 999)}"
            
            # Offset start time per session
            session_start = base_start_time + timedelta(minutes=i * 15 + self.rng.randint(0, 5))

            if label == "NORMAL":
                events = generate_normal_session(session_id, student_id, session_start, self.rng)
            elif label == "NORMAL_WITH_REFERENCE":
                events = generate_normal_with_reference_session(session_id, student_id, session_start, self.rng)
            elif label == "SUSPICIOUS":
                events = generate_suspicious_session(session_id, student_id, session_start, self.rng)
            elif label == "AI_ASSISTED":
                events = generate_ai_assisted_session(session_id, student_id, session_start, self.rng)
            else:
                raise ValueError(f"Unknown session label profile: {label}")

            all_events.extend(events)

            # Metadata recording
            start_iso = events[0]["timestamp"]
            end_iso = events[-1]["timestamp"]
            labeled_sessions.append({
                "session_id": session_id,
                "student_id": student_id,
                "label": label,
                "start_time": start_iso,
                "end_time": end_iso,
                "event_count": len(events),
            })

        return all_events, labeled_sessions

    def export_dataset(
        self,
        raw_output_path: str = "data/synthetic/raw/raw_events.jsonl",
        labeled_output_path: str = "data/synthetic/labeled/labeled_sessions.csv",
    ) -> Tuple[str, str]:
        """Generate and write synthetic raw events JSONL and labeled CSV."""
        all_events, labeled_sessions = self.generate_dataset()

        # Export Raw Events JSONL
        os.makedirs(os.path.dirname(os.path.abspath(raw_output_path)), exist_ok=True)
        with open(raw_output_path, "w", encoding="utf-8") as f:
            for event in all_events:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")

        # Export Labeled Sessions CSV
        os.makedirs(os.path.dirname(os.path.abspath(labeled_output_path)), exist_ok=True)
        df_labels = pd.DataFrame(labeled_sessions)
        df_labels.to_csv(labeled_output_path, index=False)

        return raw_output_path, labeled_output_path

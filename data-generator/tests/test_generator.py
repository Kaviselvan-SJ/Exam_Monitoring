import os
import tempfile
import pandas as pd
import pytest

from generator import SyntheticDataGenerator


def test_generator_reproducibility():
    gen1 = SyntheticDataGenerator(seed=42, num_sessions=10)
    events1, labels1 = gen1.generate_dataset()

    gen2 = SyntheticDataGenerator(seed=42, num_sessions=10)
    events2, labels2 = gen2.generate_dataset()

    assert len(events1) == len(events2)
    assert labels1 == labels2
    assert events1[0]["event_id"] == events2[0]["event_id"]
    assert events1[0]["timestamp"] == events2[0]["timestamp"]


def test_generator_class_distribution():
    dist = {
        "NORMAL": 0.50,
        "NORMAL_WITH_REFERENCE": 0.30,
        "SUSPICIOUS": 0.10,
        "AI_ASSISTED": 0.10,
    }
    gen = SyntheticDataGenerator(seed=123, num_sessions=20, distribution=dist)
    events, labels = gen.generate_dataset()

    df_labels = pd.DataFrame(labels)
    counts = df_labels["label"].value_counts().to_dict()

    assert counts["NORMAL"] == 10
    assert counts["NORMAL_WITH_REFERENCE"] == 6
    assert counts["SUSPICIOUS"] == 2
    assert counts["AI_ASSISTED"] == 2


def test_generator_export():
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_path = os.path.join(tmpdir, "raw", "raw_events.jsonl")
        labeled_path = os.path.join(tmpdir, "labeled", "labeled_sessions.csv")

        gen = SyntheticDataGenerator(seed=99, num_sessions=5)
        gen.export_dataset(raw_output_path=raw_path, labeled_output_path=labeled_path)

        assert os.path.exists(raw_path)
        assert os.path.exists(labeled_path)

        df_labels = pd.read_csv(labeled_path)
        assert len(df_labels) == 5
        assert set(df_labels.columns) == {"session_id", "student_id", "label", "start_time", "end_time", "event_count"}

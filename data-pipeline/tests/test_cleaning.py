import sys
import os
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from ingestion import load_raw_jsonl
from validation import validate_raw_dataframe
from cleaning import clean_events_dataframe


def test_ingestion_validation_and_cleaning(synthetic_raw_jsonl):
    # 1. Ingestion
    df = load_raw_jsonl(synthetic_raw_jsonl)
    assert len(df) == 9

    # 2. Validation
    valid_df, invalid_df = validate_raw_dataframe(df)
    assert len(invalid_df) >= 1
    assert "EVT-BAD" not in valid_df["event_id"].values

    # 3. Cleaning & Deduplication
    clean_df = clean_events_dataframe(valid_df)
    # EVT-204 duplicate should be removed
    evt_ids = clean_df["event_id"].tolist()
    assert evt_ids.count("EVT-204") == 1
    assert "timestamp_dt" in clean_df.columns

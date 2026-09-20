import sys
import os
import tempfile
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from pipeline import run_data_pipeline


def test_end_to_end_data_pipeline(synthetic_raw_jsonl):
    with tempfile.TemporaryDirectory() as tmpdir:
        parquet_out = os.path.join(tmpdir, "clean_events.parquet")
        csv_out = os.path.join(tmpdir, "session_features.csv")

        clean_df, feature_df = run_data_pipeline(
            raw_input_path=synthetic_raw_jsonl,
            clean_output_path=parquet_out,
            feature_output_path=csv_out,
        )

        # 1. Verify Parquet output file
        assert os.path.exists(parquet_out)
        parquet_df = pd.read_parquet(parquet_out)
        assert len(parquet_df) == len(clean_df)
        assert "event_id" in parquet_df.columns

        # 2. Verify CSV output file
        assert os.path.exists(csv_out)
        csv_df = pd.read_csv(csv_out)
        assert len(csv_df) == len(feature_df)
        assert "session_id" in csv_df.columns
        assert "suspicious_sequence_count" in csv_df.columns

        # SES-200 should have suspicious_sequence_count == 1
        ses_200 = csv_df[csv_df["session_id"] == "SES-200"]
        assert len(ses_200) == 1
        assert ses_200.iloc[0]["suspicious_sequence_count"] == 1

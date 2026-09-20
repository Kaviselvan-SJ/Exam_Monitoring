import argparse
import logging
import os
import sys
from typing import Tuple
import pandas as pd


# Add src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ingestion import load_raw_jsonl
from validation import validate_raw_dataframe
from cleaning import clean_events_dataframe
from sessionization import group_events_by_session
from features import extract_all_session_features

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger(__name__)


def run_data_pipeline(
    raw_input_path: str,
    clean_output_path: str = "data/cleaned/clean_events.parquet",
    feature_output_path: str = "data/features/session_features.csv",
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Execute end-to-end data processing and feature engineering pipeline.
    
    Returns:
        Tuple of (clean_events_dataframe, session_features_dataframe)
    """
    logger.info("Step 1/5: Ingesting raw event logs from %s...", raw_input_path)
    raw_df = load_raw_jsonl(raw_input_path)
    logger.info("Ingested %d raw event records.", len(raw_df))

    logger.info("Step 2/5: Validating raw schema and event types...")
    valid_df, invalid_df = validate_raw_dataframe(raw_df)
    if len(invalid_df) > 0:
        logger.warning("Filtered %d invalid event records.", len(invalid_df))

    logger.info("Step 3/5: Cleaning and normalizing event timestamps & deduplicating...")
    clean_df = clean_events_dataframe(valid_df)
    logger.info("Cleaned dataset contains %d events.", len(clean_df))

    # Save cleaned events to parquet
    os.makedirs(os.path.dirname(os.path.abspath(clean_output_path)), exist_ok=True)
    # Exclude temporary datetime object if present before saving to parquet
    export_df = clean_df.copy()
    if "timestamp_dt" in export_df.columns:
        export_df = export_df.drop(columns=["timestamp_dt"])
    
    # Parquet conversion of dict column to string for compatibility
    if "data" in export_df.columns:
        export_df["data"] = export_df["data"].astype(str)

    export_df.to_parquet(clean_output_path, index=False)
    logger.info("Saved cleaned events to Parquet: %s", clean_output_path)

    logger.info("Step 4/5: Sessionizing and extracting behavioral features...")
    feature_rows = []
    for session_id, session_events in group_events_by_session(clean_df):
        features = extract_all_session_features(session_id, session_events)
        feature_rows.append(features)

    if feature_rows:
        features_df = pd.DataFrame(feature_rows)
    else:
        features_df = pd.DataFrame(columns=["session_id", "student_id"])

    # Handle missing values (fill NaNs with 0.0 or defaults)
    features_df = features_df.fillna(0.0)

    logger.info("Step 5/5: Exporting session feature matrix...")
    os.makedirs(os.path.dirname(os.path.abspath(feature_output_path)), exist_ok=True)
    features_df.to_csv(feature_output_path, index=False)
    logger.info("Saved %d session feature rows to CSV: %s", len(features_df), feature_output_path)

    return clean_df, features_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Academic Integrity Monitoring Data Pipeline")
    parser.add_argument("--raw-input", type=str, default="data/raw", help="Path to raw JSONL logs directory or file")
    parser.add_argument("--clean-output", type=str, default="data/cleaned/clean_events.parquet", help="Path to output Parquet file")
    parser.add_argument("--feature-output", type=str, default="data/features/session_features.csv", help="Path to output CSV file")

    args = parser.parse_args()
    run_data_pipeline(args.raw_input, args.clean_output, args.feature_output)

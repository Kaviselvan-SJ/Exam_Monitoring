import argparse
import logging
import os
import sys
import pandas as pd

# Add src and data-pipeline/src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pipeline_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data-pipeline", "src"))
if pipeline_src not in sys.path:
    sys.path.insert(0, pipeline_src)

from generator import SyntheticDataGenerator
from pipeline import run_data_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Academic Integrity Synthetic Behavioral Dataset Generator")
    parser.add_argument("--seed", type=int, default=42, help="Reproducible random seed (default: 42)")
    parser.add_argument("--num-sessions", type=int, default=100, help="Total synthetic sessions to generate (default: 100)")
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/synthetic",
        help="Base output directory for synthetic dataset (default: data/synthetic)",
    )
    parser.add_argument(
        "--feature-output",
        type=str,
        default="data/features/synthetic_session_features.csv",
        help="Path for final extracted synthetic session features CSV (default: data/features/synthetic_session_features.csv)",
    )

    args = parser.parse_args()

    raw_path = os.path.join(args.output_dir, "raw", "raw_events.jsonl")
    labeled_path = os.path.join(args.output_dir, "labeled", "labeled_sessions.csv")
    clean_parquet_path = os.path.join(args.output_dir, "cleaned", "clean_events.parquet")

    logger.info("Generating %d synthetic sessions with seed %d...", args.num_sessions, args.seed)
    generator = SyntheticDataGenerator(seed=args.seed, num_sessions=args.num_sessions)
    generator.export_dataset(raw_output_path=raw_path, labeled_output_path=labeled_path)
    logger.info("Exported synthetic raw events to: %s", raw_path)
    logger.info("Exported session labels metadata to: %s", labeled_path)

    logger.info("Running Module 5 Feature Pipeline on synthetic dataset...")
    clean_df, feature_df = run_data_pipeline(
        raw_input_path=raw_path,
        clean_output_path=clean_parquet_path,
        feature_output_path=args.feature_output,
    )

    # Merge target label into feature dataframe
    labels_df = pd.read_csv(labeled_path)
    merged_features = pd.merge(
        feature_df,
        labels_df[["session_id", "label"]],
        on="session_id",
        how="left",
    )
    
    # Save combined labeled feature matrix for ML model training
    os.makedirs(os.path.dirname(os.path.abspath(args.feature_output)), exist_ok=True)
    merged_features.to_csv(args.feature_output, index=False)
    logger.info("Successfully saved labeled ML feature dataset (%d rows) to: %s", len(merged_features), args.feature_output)


if __name__ == "__main__":
    main()

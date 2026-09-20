import argparse
import json
import os
import sys
import pandas as pd

# Add ml/src and risk_engine/src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ml_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ml", "src"))
if ml_src not in sys.path:
    sys.path.insert(0, ml_src)

from risk_schemas import ScoringConfig
from scoring import RiskScoringEngine
from inference import BehavioralInferenceEngine




def main():
    parser = argparse.ArgumentParser(description="Academic Integrity Risk Scoring Engine CLI")
    parser.add_argument(
        "--data-path",
        type=str,
        default="data/features/synthetic_session_features.csv",
        help="Path to feature dataset CSV",
    )
    parser.add_argument(
        "--model-dir",
        type=str,
        default="ml/models",
        help="Directory containing trained ML models",
    )
    parser.add_argument(
        "--session-id",
        type=str,
        default=None,
        help="Session ID to score (default: first row in dataset)",
    )

    args = parser.parse_args()

    if not os.path.exists(args.data_path):
        print(f"Feature dataset not found at: {args.data_path}")
        sys.exit(1)

    df_features = pd.read_csv(args.data_path)
    if args.session_id and "session_id" in df_features.columns:
        match = df_features[df_features["session_id"] == args.session_id]
        if not match.empty:
            sample_row = match.iloc[0].to_dict()
        else:
            sample_row = df_features.iloc[0].to_dict()
    else:
        sample_row = df_features.iloc[0].to_dict()

    # 1. ML Inference Engine prediction
    ml_engine = BehavioralInferenceEngine(model_dir=args.model_dir)
    ml_result = ml_engine.predict_session(sample_row)

    # 2. Risk Scoring Engine evaluation
    risk_engine = RiskScoringEngine(config=ScoringConfig())
    scoring_result = risk_engine.calculate_session_risk(
        features=sample_row,
        ml_predicted_label=ml_result["predicted_label"],
        ml_probabilities=ml_result["probabilities"],
        anomaly_risk_score=ml_result["anomaly_risk_score"],
    )

    # 3. Output clean JSON
    print("\n==================================================")
    print("         SESSION RISK SCORING REPORT")
    print("==================================================")
    print(scoring_result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

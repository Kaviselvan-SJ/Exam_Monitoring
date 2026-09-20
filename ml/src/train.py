import argparse
import json
import os
import sys
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

# Add ml/src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing import preprocess_pipeline
from evaluate import evaluate_classifier_model, print_evaluation_summary
from anomaly import IsolationForestAnomalyDetector


def train_and_select_best_model(
    data_path: str = "data/features/synthetic_session_features.csv",
    output_model_dir: str = "ml/models",
    output_report_dir: str = "ml/reports",
) -> None:
    """Train supervised classifiers and Isolation Forest anomaly detector, evaluate, select best, and serialize artifacts."""
    print(f"Loading and preprocessing feature dataset from: {data_path}...")
    (
        X_train,
        X_test,
        y_train,
        y_test,
        scaler,
        label_encoder,
        feature_names,
    ) = preprocess_pipeline(data_path, target_col="label", test_size=0.2, random_state=42)

    print(f"Train samples: {len(X_train)} | Test samples: {len(X_test)} | Features: {len(feature_names)}")

    # Initialize supervised models
    models = {
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "xgboost": XGBClassifier(eval_metric="mlogloss", random_state=42),

    }

    all_metrics = {}
    trained_models = {}

    print("\nTraining supervised models...")
    for model_name, model in models.items():
        print(f"Fitting {model_name}...")
        model.fit(X_train, y_train)
        metrics = evaluate_classifier_model(model, X_test, y_test, label_encoder)
        print_evaluation_summary(model_name, metrics)

        all_metrics[model_name] = metrics
        trained_models[model_name] = model

    # Select best model based on Precision (Macro) and F1-Score (Macro)
    # Higher priority given to Precision to prevent false positive accusations
    best_name = max(
        all_metrics.keys(),
        key=lambda name: (all_metrics[name]["precision_macro"], all_metrics[name]["f1_macro"]),
    )
    best_model = trained_models[best_name]
    print(f"\n*** BEST MODEL SELECTED: {best_name.upper()} (Precision Macro: {all_metrics[best_name]['precision_macro']:.4f}, F1 Macro: {all_metrics[best_name]['f1_macro']:.4f}) ***")


    # Train Unsupervised Isolation Forest Anomaly Detector
    print("\nTraining unsupervised Isolation Forest Anomaly Detector...")
    isolation_forest = IsolationForestAnomalyDetector(contamination=0.15, random_state=42)
    isolation_forest.fit(X_train)
    iso_test_scores = isolation_forest.calculate_risk_score(X_test)
    print(f"Isolation Forest trained successfully. Mean Test Risk Score: {iso_test_scores.mean():.4f}")

    # Serialize Artifacts
    os.makedirs(output_model_dir, exist_ok=True)
    os.makedirs(output_report_dir, exist_ok=True)

    joblib.dump(best_model, os.path.join(output_model_dir, "best_model.pkl"))
    joblib.dump(scaler, os.path.join(output_model_dir, "preprocessor.pkl"))
    joblib.dump(label_encoder, os.path.join(output_model_dir, "label_encoder.pkl"))
    isolation_forest.save(os.path.join(output_model_dir, "isolation_forest.pkl"))

    with open(os.path.join(output_model_dir, "feature_names.json"), "w", encoding="utf-8") as f:
        json.dump(feature_names, f, indent=2)

    # Save metrics report JSON
    summary_report = {
        "best_model_selected": best_name,
        "models": all_metrics,
    }
    with open(os.path.join(output_report_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(summary_report, f, indent=2)

    print(f"\nSuccessfully saved all serialized artifacts to: {output_model_dir}")
    print(f"Successfully saved evaluation report to: {os.path.join(output_report_dir, 'metrics.json')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Academic Integrity Model Training Pipeline")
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
        help="Directory to save trained model artifacts",
    )
    parser.add_argument(
        "--report-dir",
        type=str,
        default="ml/reports",
        help="Directory to save evaluation report JSON",
    )

    args = parser.parse_args()
    train_and_select_best_model(args.data_path, args.model_dir, args.report_dir)

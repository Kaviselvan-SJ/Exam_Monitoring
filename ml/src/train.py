import argparse
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

# Add ml/src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from preprocessing import load_dataset, prepare_features_and_target
from evaluate import evaluate_classifier_model, print_evaluation_summary
from anomaly import IsolationForestAnomalyDetector


ONLINE_FEATURES = [
    "context_switch_count", "search_count", "external_site_count", "ai_site_visit_count",
    "copy_count", "search_to_copy_time",
]


def training_splits(data: pd.DataFrame):
    data = data.reset_index(drop=True)
    features, labels, names = prepare_features_and_target(data)
    if "student_id" in data and (data["student_id"].isna().any() or data["student_id"].astype(str).str.strip().eq("").any()):
        raise ValueError("Every training row must have a student group when student_id is supplied")

    def split(indices, folds):
        y = labels.iloc[indices]
        if "student_id" in data:
            groups = data.iloc[indices]["student_id"]
            splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=42)
            expected = set(labels)
            for train, held_out in splitter.split(features.iloc[indices], y, groups):
                if set(y.iloc[train]) == expected and set(y.iloc[held_out]) == expected:
                    return indices[train], indices[held_out]
            raise ValueError("Insufficient independent student groups to cover every class")
        return train_test_split(indices, test_size=1 / folds, random_state=42, stratify=y)

    candidates, test = split(features.index.to_numpy(), 5)
    train, validation = split(candidates, 4)
    encoder = LabelEncoder().fit(labels.iloc[train])
    scaler = StandardScaler().fit(features.iloc[train])
    return (
        tuple(pd.DataFrame(scaler.transform(features.iloc[indices]), columns=names, index=indices)
              for indices in (train, validation, test)),
        tuple(encoder.transform(labels.iloc[indices]) for indices in (train, validation, test)),
        scaler, encoder, names,
    )


def train_and_select_best_model(
    data_path: str = "data/features/synthetic_session_features.csv",
    output_model_dir: str = "ml/models",
    output_report_dir: str = "ml/reports",
    online: bool = False,
) -> None:
    """Train supervised classifiers and Isolation Forest anomaly detector, evaluate, select best, and serialize artifacts."""
    print(f"Loading and preprocessing feature dataset from: {data_path}...")
    dataset = load_dataset(data_path).reset_index(drop=True)
    if online:
        dataset = dataset[["session_id", "student_id", *ONLINE_FEATURES, "label"]]
        if dataset["session_id"].isna().any() or dataset["session_id"].duplicated().any():
            raise ValueError("Online training requires one row per distinct session")
    (X_train, X_validation, X_test), (y_train, y_validation, y_test), scaler, label_encoder, feature_names = (
        training_splits(dataset)
    )

    print(f"Train: {len(X_train)} | Validation: {len(X_validation)} | Held-out test: {len(X_test)}")

    # Initialize supervised models
    models = {
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=100, min_samples_leaf=3, random_state=42),
        "xgboost": XGBClassifier(eval_metric="mlogloss", random_state=42, n_jobs=2),

    }

    all_metrics = {}
    trained_models = {}

    print("\nTraining supervised models...")
    for model_name, model in models.items():
        print(f"Fitting {model_name}...")
        model.fit(X_train, y_train)
        metrics = evaluate_classifier_model(model, X_validation, y_validation, label_encoder)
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
    test_metrics = evaluate_classifier_model(best_model, X_test, y_test, label_encoder)
    print_evaluation_summary(f"{best_name} held-out test", test_metrics)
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
        "features": feature_names,
        "student_count": int(dataset.student_id.nunique()) if "student_id" in dataset else None,
        "majority_baseline_accuracy": float((y_test == pd.Series(y_train).mode()[0]).mean()),
        "validation_models": all_metrics,
        "held_out_test": test_metrics,
        "split_sizes": {"train": len(X_train), "validation": len(X_validation), "test": len(X_test)},
        "dataset_sha256": sha256(Path(data_path).read_bytes()).hexdigest(),
        "split_strategy": "student_grouped" if "student_id" in dataset else "stratified_rows",
        "probabilities_calibrated": False,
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

    parser.add_argument("--online", action="store_true", help="Use features supported by the online clients")
    args = parser.parse_args()
    train_and_select_best_model(args.data_path, args.model_dir, args.report_dir, online=args.online)

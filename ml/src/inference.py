import argparse
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import joblib
import numpy as np
import pandas as pd
from typing import Any, Dict, Union

# Add ml/src to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anomaly import IsolationForestAnomalyDetector


class BehavioralInferenceEngine:
    """Real-time Behavioral Risk & Anomaly Scoring Inference Engine."""

    def __init__(self, model_dir: str = "ml/models"):
        self.model_dir = model_dir
        self.model_path = os.path.join(model_dir, "best_model.pkl")
        self.scaler_path = os.path.join(model_dir, "preprocessor.pkl")
        self.encoder_path = os.path.join(model_dir, "label_encoder.pkl")
        self.iso_path = os.path.join(model_dir, "isolation_forest.pkl")
        self.features_path = os.path.join(model_dir, "feature_names.json")

        self._load_artifacts()
        digest = sha256()
        for artifact in (self.model_path, self.scaler_path, self.encoder_path, self.iso_path, self.features_path):
            content = Path(artifact).read_bytes()
            if artifact == self.features_path:
                # Git may check out the feature list with Windows line endings.
                content = content.replace(b"\r\n", b"\n")
            digest.update(sha256(content).digest())
        self.model_version = digest.hexdigest()

    def _load_artifacts(self) -> None:
        """Load trained models and preprocessing artifacts from disk."""
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Trained model artifact not found at: {self.model_path}")

        self.model = joblib.load(self.model_path)
        self.scaler = joblib.load(self.scaler_path)
        self.label_encoder = joblib.load(self.encoder_path)
        self.isolation_forest = IsolationForestAnomalyDetector.load(self.iso_path)

        with open(self.features_path, "r", encoding="utf-8") as f:
            self.feature_names = json.load(f)

    def predict_session(
        self, session_features: Union[Dict[str, Any], pd.DataFrame]
    ) -> Dict[str, Any]:
        """Predict behavioral label, class probabilities, anomaly risk score, and composite risk index.
        
        Args:
            session_features: Dictionary or single-row DataFrame containing quantitative session features.
            
        Returns:
            Dictionary containing prediction analysis results.
        """
        if isinstance(session_features, dict):
            df = pd.DataFrame([session_features])
        elif isinstance(session_features, pd.DataFrame):
            df = session_features.copy()
        else:
            raise ValueError("session_features must be a dictionary or pandas DataFrame")

        if len(df) != 1:
            raise ValueError("Inference requires exactly one session row")

        session_id = df.iloc[0].get("session_id", "UNKNOWN_SESSION")
        if not set(self.feature_names).intersection(df.columns):
            raise ValueError("No recognized behavioral features were supplied")
        # Legacy feature exports can omit newer counters. Match training's missing-value policy.
        X_input = df.reindex(columns=self.feature_names).fillna(0.0)
        X_scaled = pd.DataFrame(self.scaler.transform(X_input), columns=self.feature_names)

        # 1. Supervised Model Prediction
        pred_encoded = self.model.predict(X_scaled)[0]
        predicted_label = str(self.label_encoder.inverse_transform([pred_encoded])[0])

        proba_arr = self.model.predict_proba(X_scaled)[0]
        classes = self.label_encoder.inverse_transform(np.asarray(self.model.classes_, dtype=int))
        probabilities = {cls: float(prob) for cls, prob in zip(classes, proba_arr)}

        # 2. Unsupervised Anomaly Risk Score
        anomaly_risk_score = float(self.isolation_forest.calculate_risk_score(X_scaled)[0])

        # score_samples is inverted above, so outliers are strictly ABOVE
        # the inverted fitted offset. Compare before rounding for presentation.
        threshold = float(-self.isolation_forest.model.offset_)
        is_outlier = anomaly_risk_score > threshold
        excess = max(0.0, anomaly_risk_score - threshold) / max(1e-12, 1.0 - threshold)

        # 3. Model-only index for offline tooling. Online reviews include rules.
        suspicious_prob = probabilities.get("SUSPICIOUS", 0.0)
        ai_prob = probabilities.get("AI_ASSISTED", 0.0)
        supervised_risk = min(1.0, suspicious_prob + ai_prob)

        composite_risk_score = float(0.70 * supervised_risk + 0.30 * excess)
        is_flagged = bool(is_outlier or composite_risk_score >= 0.50 or predicted_label in ["SUSPICIOUS", "AI_ASSISTED"])

        return {
            "session_id": session_id,
            "predicted_label": predicted_label,
            "probabilities": probabilities,
            "anomaly_risk_score": anomaly_risk_score,
            "anomaly_threshold": threshold,
            "is_anomaly": is_outlier,
            "anomaly_excess": excess,
            "composite_risk_score": round(composite_risk_score, 4),
            "is_flagged": is_flagged,
        }


def load_session_row(data_path, session_id=None):
    """Resolve one feature record without accidentally scoring a different session."""
    rows = pd.read_csv(data_path, dtype={"session_id": str})
    if session_id is not None:
        if "session_id" not in rows:
            raise ValueError("The CSV has no session_id column")
        rows = rows[rows["session_id"] == session_id]
        if len(rows) != 1:
            raise ValueError("Expected exactly one matching session")
    if rows.empty:
        raise ValueError("The CSV contains no sessions")
    return rows.iloc[0].to_dict()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Academic Integrity Session Inference Engine")
    parser.add_argument(
        "--data-path",
        type=str,
        default="data/features/synthetic_session_features.csv",
        help="Path to feature dataset CSV for test inference",
    )
    parser.add_argument(
        "--session-id",
        type=str,
        default=None,
        help="Optional session_id to run test inference on",
    )

    parser.add_argument("--model-dir", default="ml/models", help="Directory containing the trained artifacts")
    args = parser.parse_args()

    engine = BehavioralInferenceEngine(model_dir=args.model_dir)
    try:
        result = engine.predict_session(load_session_row(args.data_path, args.session_id))
    except ValueError as error:
        parser.error(str(error))
    print("\n==================================================")
    print("        INFERENCE PREDICTION RESULT")
    print("==================================================")
    print(json.dumps(result, indent=2))

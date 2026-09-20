import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional
import pandas as pd

# Add repository root and modules to sys.path to enable imports
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
for module in ["data-pipeline/src", "ml/src", "risk_engine/src"]:
    path = os.path.join(BASE_DIR, module)
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from cleaning import clean_events_dataframe
    from features import extract_all_session_features
except ImportError:
    clean_events_dataframe = None
    extract_all_session_features = None

try:
    from inference import BehavioralInferenceEngine
except ImportError:
    BehavioralInferenceEngine = None

try:
    from scoring import RiskScoringEngine
    from risk_schemas import ScoringConfig
except ImportError:
    RiskScoringEngine = None
    ScoringConfig = None

logger = logging.getLogger(__name__)


class SessionAnalysisService:
    """End-to-end automated session analysis service integrating Data Pipeline, ML Inference, and Risk Scoring."""

    def __init__(self, db: Optional[Any] = None):
        self.db = db
        self.model_dir = os.path.join(BASE_DIR, "ml", "models")
        self.inference_engine = None
        self.risk_engine = None

        if BehavioralInferenceEngine and os.path.exists(os.path.join(self.model_dir, "best_model.pkl")):
            try:
                self.inference_engine = BehavioralInferenceEngine(model_dir=self.model_dir)
            except Exception as e:
                logger.warning("Could not load ML inference engine: %s", e)

        if RiskScoringEngine:
            try:
                self.risk_engine = RiskScoringEngine()
            except Exception as e:
                logger.warning("Could not load Risk Scoring Engine: %s", e)

    def analyze_session_events(
        self, session_id: str, student_id: str, raw_events: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Process raw events, calculate feature vector, run ML inference and Risk Engine, return structured results."""
        if not raw_events:
            return self._default_empty_analysis(session_id, student_id)

        try:
            # 1. Clean & Normalize Events
            df_raw = pd.DataFrame(raw_events)
            if clean_events_dataframe and not df_raw.empty:
                df_clean = clean_events_dataframe(df_raw)
            else:
                df_clean = df_raw

            # 2. Extract Behavioral Features
            if extract_all_session_features and not df_clean.empty:
                features = extract_all_session_features(session_id, df_clean)
            else:
                features = {"session_id": session_id, "student_id": student_id}

            features["session_id"] = session_id
            features["student_id"] = student_id

            # 3. Machine Learning Inference
            ml_result = {}
            if self.inference_engine:
                try:
                    ml_result = self.inference_engine.predict_session(features)
                except Exception as e:
                    logger.warning("ML prediction failed for session %s: %s", session_id, e)

            predicted_label = ml_result.get("predicted_label", "NORMAL")
            probabilities = ml_result.get("probabilities", {"NORMAL": 0.95, "SUSPICIOUS": 0.05})
            anomaly_score = ml_result.get("anomaly_risk_score", 0.05)

            # 4. Risk Engine Scoring & Indicators
            if self.risk_engine:
                score_result = self.risk_engine.calculate_session_risk(
                    features=features,
                    ml_predicted_label=predicted_label,
                    ml_probabilities=probabilities,
                    anomaly_risk_score=anomaly_score,
                )
                res_dict = score_result.model_dump()
                res_dict["features"] = features
                return res_dict
            else:
                # Fallback calculation
                comp_score = float(ml_result.get("composite_risk_score", 0.10))
                return {
                    "session_id": session_id,
                    "student_id": student_id,
                    "risk_score": comp_score,
                    "risk_level": "LOW" if comp_score < 0.3 else ("MEDIUM" if comp_score < 0.6 else "HIGH"),
                    "ml_predicted_label": predicted_label,
                    "indicators": [],
                    "explanation": f"Session processed with risk score {comp_score:.2f}.",
                    "features": features,
                }

        except Exception as e:
            logger.error("Error analyzing session %s: %s", session_id, e, exc_info=True)
            return self._default_empty_analysis(session_id, student_id)

    def _default_empty_analysis(self, session_id: str, student_id: str) -> Dict[str, Any]:
        return {
            "session_id": session_id,
            "student_id": student_id,
            "risk_score": 0.0,
            "risk_level": "LOW",
            "ml_predicted_label": "NORMAL",
            "indicators": [],
            "explanation": "No telemetry events captured yet for this examination session.",
            "features": {},
        }


default_analysis_service = SessionAnalysisService()

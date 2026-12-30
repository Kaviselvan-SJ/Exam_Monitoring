import logging
import os
import sys
from typing import Any, Dict, List, Optional
import pandas as pd
from services.activity import activity_features
from services.assessment import summarize_assessment

# Add repository root and modules to sys.path to enable imports
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
for module in ["data-pipeline/src", "ml/src", "risk_engine/src"]:
    path = os.path.join(BASE_DIR, module)
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from cleaning import clean_events_dataframe
    from features import extract_all_session_features, observed_ai_navigation
except ImportError:
    clean_events_dataframe = None
    extract_all_session_features = None
    observed_ai_navigation = None

try:
    from inference import BehavioralInferenceEngine
except ImportError:
    BehavioralInferenceEngine = None

try:
    from scoring import RiskScoringEngine
except ImportError:
    RiskScoringEngine = None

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
        self, session_id: str, student_id: str, raw_events: List[Dict[str, Any]], *, shared_ids=(), reference_code=None
    ) -> Dict[str, Any]:
        result = {
            "session_id": session_id,
            "student_id": student_id,
            "analysis_status": "NO_EVIDENCE",
            "ml_status": "NOT_RUN",
            "risk_score": None,
            "risk_level": None,
            "ml_predicted_label": None,
            "ml_probabilities": None,
            "ml_anomaly_score": None,
            "model_version": None,
            "analysis_version": "behavioral-v4",
            "review_summary": None,
            "ml_anomaly_threshold": None,
            "ml_is_anomaly": None,
            "score_components": None,
            "indicators": [],
            "features": {},
            "coverage": {"received": len(raw_events), "analyzed": 0},
            "total_events": 0,
            "explanation": "No usable behavioral events were captured for analysis.",
        }
        behavior = [event for event in raw_events
                    if event.get("event_type") not in ("STUDENT_SUBMITTED", "EXAM_ENDED")]
        if not behavior:
            return result
        if not (clean_events_dataframe and extract_all_session_features and self.risk_engine):
            result.update(analysis_status="UNAVAILABLE", explanation="The analysis pipeline is unavailable.")
            return result

        try:
            clean = clean_events_dataframe(pd.DataFrame(behavior))
            count = len(clean)
            result.update(total_events=count, coverage={"received": len(raw_events), "analyzed": count,
                                                 "lifecycle": len(raw_events) - len(behavior),
                                                 "excluded": len(behavior) - count})
            if not count:
                return result
            references = {}
            features = extract_all_session_features(session_id, clean, references)
            features.update(activity_features(clean.to_dict("records"), observed_ai_navigation, references,
                                              shared_ids, reference_code))
            features.update(session_id=session_id, student_id=student_id)
            result.update(analysis_status="READY", ml_status="UNAVAILABLE", features=features,
                          explanation="Rule findings are available. The machine-learning result is unavailable.")
            prediction = None
            if self.inference_engine:
                try:
                    prediction = self.inference_engine.predict_session(features)
                except Exception:
                    logger.warning("Inference failed for session %s", session_id, exc_info=True)

            score = self.risk_engine.calculate_session_risk(
                features=features,
                ml_predicted_label=prediction["predicted_label"] if prediction else "UNKNOWN",
                ml_probabilities=prediction["probabilities"] if prediction else None,
                anomaly_risk_score=prediction["anomaly_excess"] if prediction else 0,
            )
            result["indicators"] = [
                {**indicator.model_dump(mode="json"),
                 "evidence_event_ids": sorted(references.get(indicator.type, set()))}
                for indicator in score.indicators
            ]
            if prediction:
                result.update(
                    ml_status="AVAILABLE", risk_score=score.risk_score, risk_level=score.risk_level.value,
                    ml_predicted_label=prediction["predicted_label"], ml_probabilities=prediction["probabilities"],
                    ml_anomaly_score=prediction["anomaly_risk_score"],
                    ml_anomaly_threshold=prediction["anomaly_threshold"],
                    ml_is_anomaly=prediction["is_anomaly"],
                    score_components=score.score_components,
                    anomaly_method="isolation_forest_fitted_offset_v2",
                    model_version=self.inference_engine.model_version, explanation=score.explanation,
                )
            result["review_summary"] = summarize_assessment(result)
            result["explanation"] = " ".join(result["review_summary"][key] for key in ("headline", "reason", "action"))
            return result
        except Exception:
            logger.exception("Analysis pipeline failed for session %s", session_id)
            result.update(analysis_status="UNAVAILABLE", ml_status="UNAVAILABLE",
                          explanation="Analysis failed before a result could be produced.")
            return result


default_analysis_service = SessionAnalysisService()

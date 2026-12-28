from typing import Any, Dict, List, Union
import pandas as pd

from risk_schemas import Indicator, RiskLevel, RiskScoreResult, ScoringConfig, SeverityLevel
from indicators import extract_behavioral_indicators
from explanation import generate_human_explanation




class RiskScoringEngine:
    """Interpretable Risk Scoring Engine integrating ML predictions and behavioral indicators."""

    def __init__(self, config: ScoringConfig = None):
        self.config = config or ScoringConfig()

    def determine_risk_level(self, score: float) -> RiskLevel:
        """Map normalized numeric score to RiskLevel enum."""
        if score <= self.config.low_level_max:
            return RiskLevel.LOW
        elif score <= self.config.medium_level_max:
            return RiskLevel.MEDIUM
        elif score <= self.config.high_level_max:
            return RiskLevel.HIGH
        else:
            return RiskLevel.REVIEW

    def calculate_session_risk(
        self,
        features: Union[Dict[str, Any], pd.Series],
        ml_predicted_label: str = "UNKNOWN",
        ml_probabilities: Dict[str, float] = None,
        anomaly_risk_score: float = 0.0,
    ) -> RiskScoreResult:
        """Calculate transparent session risk score, extract indicators, and build human explanation.
        
        Args:
            features: Dictionary or Series of quantitative behavioral features.
            ml_predicted_label: Predicted label from ML model.
            ml_probabilities: Class probabilities dict from ML model.
            anomaly_risk_score: Normalized Isolation Forest anomaly risk score [0.0, 1.0].
            
        Returns:
            RiskScoreResult Pydantic schema object.
        """
        ml_probabilities = ml_probabilities or {}
        
        # 1. Extract rule-based behavioral indicators
        indicators = extract_behavioral_indicators(
            features=features,
            ml_predicted_label=ml_predicted_label,
            config=self.config,
        )

        # 2. Compute Base ML Risk
        p_suspicious = ml_probabilities.get("SUSPICIOUS", 0.0)
        p_ai = ml_probabilities.get("AI_ASSISTED", 0.0)
        ml_base_risk = max(p_suspicious, p_ai)
        
        if ml_predicted_label in ["SUSPICIOUS", "AI_ASSISTED"] and ml_base_risk < 0.5:
            ml_base_risk = 0.70

        # 3. Compute Indicator Penalty Score
        indicator_penalty = 0.0
        for ind in indicators:
            if ind.severity == SeverityLevel.HIGH:
                indicator_penalty += 0.20
            elif ind.severity == SeverityLevel.MEDIUM:
                indicator_penalty += 0.10
            elif ind.severity == SeverityLevel.LOW:
                indicator_penalty += 0.05

        indicator_penalty = min(1.0, indicator_penalty)

        # 4. Weighted Composite Risk Score Calculation
        # Weights: 50% ML Model Base, 25% Isolation Forest Anomaly, 25% Behavioral Rule Indicators
        composite_score = (
            0.50 * ml_base_risk +
            0.25 * anomaly_risk_score +
            0.25 * indicator_penalty
        )

        # Academic integrity policy: Prohibited application or website access escalates candidate risk
        has_critical_violation = any(
            ind.type in ("BLOCKED_APPLICATION_DETECTED", "BLOCKED_WEBSITE_ACCESS") for ind in indicators
        )
        if has_critical_violation:
            composite_score = max(composite_score, 0.75)

        # Keep observed activity visible even when the trained model lacks these features.
        composite_score = max(composite_score, float(features.get("rule_score", 0.0)))
        final_risk_score = round(float(max(0.0, min(1.0, composite_score))), 2)

        # 5. Determine Risk Level Category
        risk_level = self.determine_risk_level(final_risk_score)

        # Extract Session & Student IDs
        if isinstance(features, dict):
            session_id = str(features.get("session_id", "UNKNOWN_SESSION"))
            student_id = str(features.get("student_id", "UNKNOWN_STUDENT"))
        elif isinstance(features, (pd.Series, pd.DataFrame)):
            session_id = str(features.get("session_id", "UNKNOWN_SESSION"))
            student_id = str(features.get("student_id", "UNKNOWN_STUDENT"))
        else:
            session_id = "UNKNOWN_SESSION"
            student_id = "UNKNOWN_STUDENT"

        # 6. Generate Human-Readable Explanation
        explanation = generate_human_explanation(
            risk_score=final_risk_score,
            risk_level=risk_level,
            ml_predicted_label=ml_predicted_label,
            indicators=indicators,
        )

        return RiskScoreResult(
            session_id=session_id,
            student_id=student_id,
            risk_score=final_risk_score,
            risk_level=risk_level,
            ml_predicted_label=ml_predicted_label,
            indicators=indicators,
            explanation=explanation,
        )

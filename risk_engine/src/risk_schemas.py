from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    REVIEW = "REVIEW"


class Indicator(BaseModel):
    type: str = Field(..., description="Unique indicator identifier code, e.g. RAPID_COPY_PASTE")
    severity: SeverityLevel = Field(..., description="Severity level of the indicator")
    description: str = Field(..., description="Human-readable explanation of why this indicator was triggered")


class ScoringConfig(BaseModel):
    """Configurable thresholds and indicator weights for risk scoring."""
    rapid_copy_paste_threshold: int = Field(default=3, description="Minimum rapid copy-paste count for trigger")
    frequent_search_threshold: int = Field(default=5, description="Minimum search query count for trigger")
    context_switch_threshold: int = Field(default=15, description="Minimum application changes in a rolling minute")
    ai_site_count_threshold: int = Field(default=1, description="Minimum AI site visit count for trigger")
    paste_to_file_modify_speed_sec: float = Field(default=3.0, description="Maximum latency in seconds between paste and file modify")

    # Risk level threshold boundaries
    low_level_max: float = Field(default=0.39, description="Max score for LOW risk level")
    medium_level_max: float = Field(default=0.64, description="Max score for MEDIUM risk level")
    high_level_max: float = Field(default=0.84, description="Max score for HIGH risk level")


class RiskScoreResult(BaseModel):
    """Interpretable Session Risk Scoring Result Schema."""
    session_id: str = Field(..., description="Session identifier string")
    student_id: str = Field(default="UNKNOWN", description="Student identifier string")
    risk_score: float = Field(..., ge=0.0, le=1.0, description="Normalized risk score between 0.0 and 1.0")
    score_components: Dict[str, float] = Field(default_factory=dict)
    risk_level: RiskLevel = Field(..., description="Risk category level: LOW, MEDIUM, HIGH, REVIEW")
    ml_predicted_label: str = Field(default="UNKNOWN", description="Predicted behavioral label from ML classifier")
    indicators: List[Indicator] = Field(default_factory=list, description="List of triggered behavioral indicators")
    explanation: str = Field(..., description="Plain-language explanation summary for proctors")
    disclaimer: str = Field(
        default="Risk score is an automated decision-support signal for instructor review, not proof of academic dishonesty.",
        description="Legal and ethical reviewer disclaimer"
    )

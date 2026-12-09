from typing import List
from risk_schemas import Indicator, RiskLevel, SeverityLevel




def generate_human_explanation(
    risk_score: float,
    risk_level: RiskLevel,
    ml_predicted_label: str,
    indicators: List[Indicator],
) -> str:
    """Generate a transparent, human-readable plain-language explanation of the risk score for human proctors."""
    if not indicators:
        return (
            f"Prediction: {ml_predicted_label}. Composite risk: {risk_level.value} ({risk_score:.2f}). "
            "No rules triggered in the analyzed events."
        )

    high_indicators = [ind for ind in indicators if ind.severity == SeverityLevel.HIGH]
    med_indicators = [ind for ind in indicators if ind.severity == SeverityLevel.MEDIUM]

    summary_parts = []
    summary_parts.append(
        f"Prediction: {ml_predicted_label}. Composite risk: {risk_level.value} ({risk_score:.2f})."
    )

    if high_indicators:
        high_types = ", ".join([ind.type for ind in high_indicators])
        summary_parts.append(f"High-severity rule findings: [{high_types}].")

    if med_indicators:
        med_types = ", ".join([ind.type for ind in med_indicators])
        summary_parts.append(f"Secondary indicators detected: [{med_types}].")

    details = " ".join([ind.description for ind in indicators])
    summary_parts.append(f"Details: {details}")

    summary_parts.append(
        "NOTE: This score is an automated decision-support review signal. It is intended to assist manual proctor inspection and does NOT constitute proof of academic dishonesty."
    )

    return " ".join(summary_parts)

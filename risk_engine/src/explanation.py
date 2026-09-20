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
            f"Session classified as '{ml_predicted_label}' with LOW risk score ({risk_score:.2f}). "
            "No suspicious behavioral indicators were triggered during this examination."
        )

    high_indicators = [ind for ind in indicators if ind.severity == SeverityLevel.HIGH]
    med_indicators = [ind for ind in indicators if ind.severity == SeverityLevel.MEDIUM]

    summary_parts = []
    summary_parts.append(
        f"Session flagged for '{risk_level.value}' (Risk Score: {risk_score:.2f}, ML Classification: '{ml_predicted_label}')."
    )

    if high_indicators:
        high_types = ", ".join([ind.type for ind in high_indicators])
        summary_parts.append(f"Critical high-severity indicators detected: [{high_types}].")

    if med_indicators:
        med_types = ", ".join([ind.type for ind in med_indicators])
        summary_parts.append(f"Secondary indicators detected: [{med_types}].")

    details = " ".join([ind.description for ind in indicators])
    summary_parts.append(f"Details: {details}")

    summary_parts.append(
        "NOTE: This score is an automated decision-support review signal. It is intended to assist manual proctor inspection and does NOT constitute proof of academic dishonesty."
    )

    return " ".join(summary_parts)

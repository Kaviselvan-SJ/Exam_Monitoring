from explanation import generate_human_explanation
from risk_schemas import Indicator, RiskLevel, SeverityLevel



def test_generate_human_explanation():
    indicators = [
        Indicator(
            type="RAPID_COPY_PASTE",
            severity=SeverityLevel.HIGH,
            description="Detected 4 rapid copy-paste actions.",
        )
    ]

    exp = generate_human_explanation(
        risk_score=0.78,
        risk_level=RiskLevel.HIGH,
        ml_predicted_label="SUSPICIOUS",
        indicators=indicators,
    )

    assert "0.78" in exp
    assert "HIGH" in exp
    assert "RAPID_COPY_PASTE" in exp
    assert "decision-support" in exp or "proof of academic dishonesty" in exp

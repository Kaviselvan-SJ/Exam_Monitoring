from risk_schemas import RiskLevel, ScoringConfig
from scoring import RiskScoringEngine



def test_scoring_engine_low_risk():
    engine = RiskScoringEngine()
    features = {
        "session_id": "SES-LOW-01",
        "student_id": "STU-01",
        "rapid_copy_paste_count": 0,
        "search_count": 0,
    }
    ml_probs = {"NORMAL": 0.95, "SUSPICIOUS": 0.01, "AI_ASSISTED": 0.01}

    result = engine.calculate_session_risk(
        features=features,
        ml_predicted_label="NORMAL",
        ml_probabilities=ml_probs,
        anomaly_risk_score=0.10,
    )

    assert result.risk_score <= 0.39
    assert result.risk_level == RiskLevel.LOW
    assert len(result.indicators) == 0


def test_scoring_engine_review_level_risk():
    engine = RiskScoringEngine()
    features = {
        "session_id": "SES-HIGH-01",
        "student_id": "STU-99",
        "rapid_copy_paste_count": 6,
        "search_count": 10,
        "external_site_count": 4,
        "suspicious_sequence_count": 2,
    }
    ml_probs = {"NORMAL": 0.01, "SUSPICIOUS": 0.10, "AI_ASSISTED": 0.89}

    result = engine.calculate_session_risk(
        features=features,
        ml_predicted_label="AI_ASSISTED",
        ml_probabilities=ml_probs,
        anomaly_risk_score=0.85,
    )

    assert result.risk_score >= 0.70
    assert result.risk_level in [RiskLevel.HIGH, RiskLevel.REVIEW]
    assert len(result.indicators) >= 3
    assert result.disclaimer is not None

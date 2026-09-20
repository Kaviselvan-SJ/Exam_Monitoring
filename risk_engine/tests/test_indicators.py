from indicators import extract_behavioral_indicators
from risk_schemas import ScoringConfig, SeverityLevel



def test_extract_indicators_high_severity():
    features = {
        "rapid_copy_paste_count": 5,
        "external_site_count": 2,
        "search_count": 6,
        "suspicious_sequence_count": 1,
    }

    indicators = extract_behavioral_indicators(
        features=features,
        ml_predicted_label="AI_ASSISTED",
        config=ScoringConfig(),
    )

    types = [ind.type for ind in indicators]
    assert "AI_SITE_INTERACTION" in types
    assert "RAPID_COPY_PASTE" in types
    assert "SUSPICIOUS_SEQUENCE_PATTERN" in types
    assert "FREQUENT_EXTERNAL_SEARCH" in types

    high_inds = [ind for ind in indicators if ind.severity == SeverityLevel.HIGH]
    assert len(high_inds) >= 2


def test_extract_indicators_normal_session():
    features = {
        "rapid_copy_paste_count": 0,
        "external_site_count": 0,
        "search_count": 0,
        "context_switch_count": 2,
    }

    indicators = extract_behavioral_indicators(
        features=features,
        ml_predicted_label="NORMAL",
        config=ScoringConfig(),
    )

    assert len(indicators) == 0

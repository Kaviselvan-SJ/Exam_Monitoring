from typing import Any, Dict, List, Union
import pandas as pd

from risk_schemas import Indicator, ScoringConfig, SeverityLevel




def extract_behavioral_indicators(
    features: Union[Dict[str, Any], pd.Series],
    ml_predicted_label: str = "UNKNOWN",
    config: ScoringConfig = None,
) -> List[Indicator]:
    """Analyze session feature signals and extract rule-based behavioral indicators with severity ratings."""
    config = config or ScoringConfig()
    indicators = []

    def get_val(key: str, default: float = 0.0) -> float:
        if isinstance(features, dict):
            val = features.get(key, default)
        elif isinstance(features, (pd.Series, pd.DataFrame)):
            val = features.get(key, default)
        else:
            val = default
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    ai_visits = get_val("ai_site_visit_count", 0)
    if ai_visits >= config.ai_site_count_threshold:
        indicators.append(
            Indicator(
                type="AI_SITE_INTERACTION",
                severity=SeverityLevel.HIGH,
                description=f"Recorded {int(ai_visits)} browser navigation(s) to a recognized AI service.",
            )
        )

    # 2. Rapid Copy Paste (HIGH)
    rapid_cp = get_val("rapid_copy_paste_count", 0)
    if rapid_cp >= config.rapid_copy_paste_threshold:
        indicators.append(
            Indicator(
                type="RAPID_COPY_PASTE",
                severity=SeverityLevel.HIGH,
                description=f"Detected {int(rapid_cp)} paste events within 3 seconds of a clipboard change.",
            )
        )

    # 3. Suspicious Event Sequence (HIGH)
    susp_seq = get_val("suspicious_sequence_count", 0)
    if susp_seq >= 1:
        indicators.append(
            Indicator(
                type="SUSPICIOUS_SEQUENCE_PATTERN",
                severity=SeverityLevel.HIGH,
                description=f"Detected {int(susp_seq)} instances of search -> copy -> paste -> file modify sequence.",
            )
        )

    # 4. Frequent External Search (MEDIUM)
    searches = get_val("search_count", 0)
    if searches >= config.frequent_search_threshold:
        indicators.append(
            Indicator(
                type="FREQUENT_EXTERNAL_SEARCH",
                severity=SeverityLevel.MEDIUM,
                description=f"Executed {int(searches)} web search queries during the examination.",
            )
        )

    # 5. High Context Switching (MEDIUM)
    context_switches = get_val("peak_app_switch_count", 0)
    if context_switches >= config.context_switch_threshold:
        indicators.append(
            Indicator(
                type="HIGH_CONTEXT_SWITCHING",
                severity=SeverityLevel.MEDIUM,
                description=f"Peak of {int(context_switches)} changes between applications within 60 seconds.",
            )
        )

    # 7. Blocked Application Launch Attempt (HIGH)
    blocked_app_count = get_val("blocked_app_count", 0) or get_val("blocked_application_count", 0)
    if blocked_app_count >= 1:
        indicators.append(
            Indicator(
                type="BLOCKED_APPLICATION_DETECTED",
                severity=SeverityLevel.HIGH,
                description=(
                    f"Restricted process observations: {int(get_val('blocked_process_count', blocked_app_count))}. "
                    f"Grouped incidents: {int(blocked_app_count)}. Detections of the same app within "
                    "30 seconds count once. Background processes may start automatically."
                ),
            )
        )

    # 8. Blocked Website Access Attempt (HIGH)
    blocked_site_count = get_val("blocked_site_count", 0) or get_val("blocked_website_count", 0)
    if blocked_site_count >= 1:
        indicators.append(
            Indicator(
                type="BLOCKED_WEBSITE_ACCESS",
                severity=SeverityLevel.HIGH,
                description=f"Restricted website navigation events: {int(blocked_site_count)}. Page access is unconfirmed.",
            )
        )

    # These describe observations only. A file change cannot establish what was pasted.
    for key, severity, description in [
        ("code_copy", SeverityLevel.MEDIUM, "Clipboard changes containing code-like text"),
        ("large_copy", SeverityLevel.LOW, "Other text clipboard changes of at least 120 characters"),
        ("web_then_copy", SeverityLevel.HIGH, "Search or AI navigation followed within 60s by code-like or large clipboard text"),
        ("copy_then_edit", SeverityLevel.MEDIUM, "Code-like or large clipboard changes followed within 30s by a workspace file change"),
        ("substantial_paste", SeverityLevel.MEDIUM, "Paste events within 30s of a code-like or large clipboard change"),
        ("shared_code", SeverityLevel.HIGH, "Complete code excerpts matching another student's clipboard in this exam"),
        ("reference_match", SeverityLevel.HIGH, "Complete clipboard excerpts matching the faculty reference code"),
    ]:
        count = int(get_val(key + "_count"))
        if count:
            indicators.append(Indicator(type=key.upper(), severity=severity, description=f"{description}: {count}."))

    return indicators


"""One faculty-facing conclusion for the evidence snapshot, independent of LLM availability."""


def summarize_assessment(result):
    f = result["features"]
    rules = {item["type"] for item in result["indicators"]}
    available = result["ml_status"] == "AVAILABLE"
    score = result["risk_score"] if available else f["rule_score"]
    priority = "Urgent review" if score >= 0.85 else "Priority review" if score >= 0.65 else (
        "Review suggested" if score >= 0.40 else "Routine review")
    apps, sites = f["blocked_app_count"], f["blocked_site_count"]
    matches = rules & {"REFERENCE_MATCH", "SHARED_CODE"}
    clipboard = rules & {"CODE_COPY", "LARGE_COPY", "WEB_THEN_COPY", "COPY_THEN_EDIT",
                         "SUBSTANTIAL_PASTE", "SUSPICIOUS_SEQUENCE_PATTERN", "RAPID_COPY_PASTE"}
    reasons, actions = [], []
    if apps or sites:
        headline = "Check restricted activity"
        if apps:
            reasons.append(f"Restricted app incidents: {apps} after grouping related process detections.")
            if f["blocked_foreground_count"]:
                reasons.append("A restricted process also appeared in the foreground within 30 seconds of detection.")
                actions.append("Check the linked foreground events against the exam policy.")
            else:
                reasons.append("No matching foreground event confirmed active use.")
                actions.append("Check for background processes before inferring deliberate use.")
        if sites:
            reasons.append(f"Restricted site events: {sites}.")
            actions.append("Verify whether the site opened or the browser redirected it.")
    elif matches:
        headline = "Check matching code"
    elif clipboard:
        headline = "Check clipboard activity"
    elif rules:
        headline = "Check the activity timeline"
        reasons.append(result["indicators"][0]["description"])
        actions.append("Compare the cited events with permitted tools and normal exam tasks.")
    elif result["ml_is_anomaly"] or score >= 0.40:
        headline = "Check an unusual activity pattern"
        reasons.append("The model raised a signal without a matching rule finding.")
        actions.append("Inspect the timeline and recording coverage before drawing any conclusion.")
    else:
        headline = "No elevated signal in the available evidence"
        reasons.append("No behavioral rule triggered." if available else "No rule triggered. The model was unavailable.")
        actions.append("Confirm the recording covered the exam before closing the review.")

    if matches:
        if "REFERENCE_MATCH" in matches:
            reasons.append("A complete clipboard excerpt matched the faculty reference.")
        if "SHARED_CODE" in matches:
            reasons.append("A complete code excerpt matched another clipboard in this exam.")
        actions.append("Compare the submission with the excerpts and permitted starter code.")
    elif clipboard:
        if f["code_copy_count"]:
            reasons.append(f"Code-like clipboard changes: {f['code_copy_count']}.")
        else:
            reasons.append("The clipboard rule detected a large change or a sequence of events.")
        actions.append("Check the submitted work. Clipboard activity alone cannot establish what was submitted.")

    if result["ml_is_anomaly"] and rules:
        reasons.append("The activity pattern also crossed the anomaly threshold.")
    if not available and rules:
        reasons.append("Only rule evidence was available.")
    return {"headline": headline, "reason": " ".join(reasons), "action": " ".join(actions),
            "priority": priority, "score": score, "rules_only": not available}

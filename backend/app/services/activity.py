"""Rules over observable activity. No file contents, clipboard text or peer IDs in results."""
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select

from models.db_models import EventDB
from utils.evidence import serialize_event

POLICY = {"BLOCKED_APPLICATION_DETECTED", "APPLICATION_BLOCKED", "BLOCKED_WEBSITE_ACCESS", "WEBSITE_BLOCKED"}
SEARCH = {"SEARCH", "SEARCH_QUERY"}
FILES = {"FILE_MODIFY", "FILE_CREATE", "FILE_RENAME"}
LIVE_TYPES = POLICY | SEARCH | FILES | {
    "AI_TOOL_INTERACTION", "AI_DOMAIN_INTERACTION", "DOMAIN_VISIT", "CLIPBOARD_COPY", "CLIPBOARD_PASTE",
}
CODE = re.compile(
    r"\b(?:def|class|function|fun|func|void|int|float|double|public|private|const|let|var|return|import|from|"
    r"for|while|if|else|printf|print|cout|select|insert|create)\b|#include|=>|:=|==|!=|\w+\s*\([^()\n]*\)"
    r"|[a-z_]\w*\s*=[^=]", re.I
)


def normalized(text):
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def code_excerpt(row):
    data = row["data"]
    if row["event_type"] != "CLIPBOARD_COPY" or row["source"] != "clipboard_monitor":
        return ""
    text = normalized(data.get("clipboard_excerpt") or "")
    if len(text) < 32 or "[REDACTED_CREDENTIAL]" in text:
        return ""
    if not re.search(r"[(){};=]|:\s*\n", text) or len(CODE.findall(text)) < 2:
        return ""
    return text


def complete_excerpt(data):
    text = data.get("clipboard_excerpt") or ""
    length = data.get("content_length", data.get("text_length", 0))
    if (data.get("text_truncated") or "[REDACTED_CREDENTIAL]" in text
            or not isinstance(length, int) or length > len(text)):
        return ""
    return normalized(text)


def shared_code_ids(events):
    """Only complete, unredacted excerpts from distinct participants in one exam."""
    groups = defaultdict(lambda: defaultdict(set))
    for event in events:
        text = code_excerpt(event)
        if text and complete_excerpt(event["data"]):
            groups[(event["session_id"], text)][event["student_id"]].add(event["event_id"])
    return {identifier for students in groups.values() if len(students) > 1
            for ids in students.values() for identifier in ids}


def exam_matches(db, exam, events, cutoff=None):
    if not exam.capture_clipboard_text or not any(code_excerpt(row) for row in events):
        return set()
    query = select(EventDB).where(EventDB.exam_session_id == exam.session_id,
                                  EventDB.event_type == "CLIPBOARD_COPY", EventDB.source == "clipboard_monitor")
    if cutoff:
        query = query.where(EventDB.created_at <= cutoff)
    return shared_code_ids(serialize_event(row, include_clipboard_text=True) for row in db.scalars(query))


def activity_features(events, observed_ai_navigation, references, shared_ids=(), reference_code=None):
    """Process a single student's chronological events, including late uploads in capture order."""
    counts = Counter()
    incidents = set()
    last_site = last_copy = None
    reference = normalized(reference_code or "")

    def record(key, *rows):
        counts[key] += 1
        references.setdefault(key.upper(), set()).update(row["event_id"] for row in rows)

    for row in events:
        kind, data = row["event_type"], row["data"]
        if kind not in LIVE_TYPES:
            continue
        when = datetime.fromisoformat(row["timestamp"])
        if kind in POLICY:
            incident = data.get("incident_id")
            if not isinstance(incident, str) or not incident or incident not in incidents:
                counts["policy"] += 1
                if isinstance(incident, str) and incident:
                    incidents.add(incident)
        elif kind in SEARCH or observed_ai_navigation(kind, row["source"], data):
            counts["search" if kind in SEARCH else "ai"] += 1
            last_site = when, row
        elif kind == "DOMAIN_VISIT":
            last_site = None
        elif kind == "CLIPBOARD_COPY" and row["source"] == "clipboard_monitor":
            last_copy = None
            code = code_excerpt(row)
            length = data.get("content_length", data.get("text_length", 0))
            large = data.get("content_type") in (None, "unicode_text", "text") and length >= 120
            if data.get("clipboard_excerpt"):
                counts["excerpt"] += 1
            if code:
                record("code_copy", row)
                if row["event_id"] in shared_ids:
                    record("shared_code", row)
            if reference and complete_excerpt(data) == reference:
                record("reference_match", row)
            if large and not code:
                record("large_copy", row)
            if large or code:
                last_copy = when, row
                if last_site and 0 <= (when - last_site[0]).total_seconds() <= 60:
                    record("web_then_copy", last_site[1], row)
        elif last_copy and 0 <= (when - last_copy[0]).total_seconds() <= 30:
            if kind in FILES and row["source"] == "file_monitor":
                record("copy_then_edit", last_copy[1], row)
                last_copy = None
            elif kind == "CLIPBOARD_PASTE" and row["source"] == "clipboard_monitor":
                record("substantial_paste", last_copy[1], row)

    return {"rule_score": rule_score(counts), **{key + "_count": counts[key] for key in (
        "excerpt", "code_copy", "large_copy", "web_then_copy", "copy_then_edit",
        "substantial_paste", "shared_code", "reference_match",
    )}}


def rule_score(counts):
    """Apply diminishing returns within a category. These weights are review heuristics."""
    policy = 0 if not counts["policy"] else 70 + min(10, 2 * (counts["policy"] - 1))
    browser = min(40, 25 + 5 * (counts["ai"] - 1)) if counts["ai"] else 0
    browser += min(10, 2 * counts["search"])
    clipboard = min(20, 10 * counts["large_copy"])
    if counts["code_copy"]:
        clipboard = min(36, 22 + 7 * (counts["code_copy"] - 1) + 3 * counts["large_copy"])
    clipboard += 15 * bool(counts["web_then_copy"]) + 15 * bool(counts["copy_then_edit"] or counts["substantial_paste"])
    if counts["shared_code"] or counts["reference_match"]:
        clipboard = max(clipboard, 70)
    # Combine independent categories without counting a signal twice at full weight.
    return round(1 - (1 - policy / 100) * (1 - browser / 100) * (1 - clipboard / 100), 2)


def update_live_score(db, part, exam, observed_ai_navigation, engine, event=None):
    scope = (EventDB.exam_session_id == part.exam_session_id, EventDB.student_id == part.student_id)
    # Frequent autosaves cannot change the score without a nearby clipboard change.
    # A delayed clipboard upload still replays the original capture order.
    if event is not None and event.event_type in FILES | {"CLIPBOARD_PASTE"}:
        recent_copy = select(EventDB.event_id).where(
            *scope, EventDB.event_type == "CLIPBOARD_COPY",
            EventDB.timestamp.between(event.timestamp - timedelta(seconds=30), event.timestamp),
        ).limit(1)
        if db.scalar(recent_copy) is None:
            return
    query = select(EventDB).where(
        *scope,
        EventDB.event_type.in_(LIVE_TYPES),
    ).order_by(EventDB.timestamp, EventDB.event_id)
    rows = (serialize_event(row, include_clipboard_text=exam.capture_clipboard_text) for row in db.scalars(query))
    part.risk_score = activity_features(rows, observed_ai_navigation, {})["rule_score"]
    part.risk_level = engine.determine_risk_level(part.risk_score).value

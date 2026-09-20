import random
from datetime import datetime, timezone
import pytest

from profiles import (
    generate_normal_session,
    generate_normal_with_reference_session,
    generate_suspicious_session,
    generate_ai_assisted_session,
)


def test_normal_session_profile():
    rng = random.Random(42)
    start_time = datetime.now(timezone.utc)
    events = generate_normal_session("SES-001", "STU-001", start_time, rng)

    assert len(events) > 0
    event_types = [e["event_type"] for e in events]
    assert "PROCESS_START" in event_types
    assert "WINDOW_ACTIVE" in event_types
    assert "FILE_MODIFY" in event_types
    assert "SEARCH_QUERY" not in event_types


def test_normal_with_reference_session_profile():
    rng = random.Random(42)
    start_time = datetime.now(timezone.utc)
    events = generate_normal_with_reference_session("SES-002", "STU-002", start_time, rng)

    assert len(events) > 0
    event_types = [e["event_type"] for e in events]
    assert "EXTERNAL_SITE_VISIT" in event_types
    assert "FILE_MODIFY" in event_types


def test_suspicious_session_profile():
    rng = random.Random(42)
    start_time = datetime.now(timezone.utc)
    events = generate_suspicious_session("SES-003", "STU-003", start_time, rng)

    assert len(events) > 0
    event_types = [e["event_type"] for e in events]
    assert "SEARCH_QUERY" in event_types
    assert "CLIPBOARD_COPY" in event_types
    assert "CLIPBOARD_PASTE" in event_types
    assert "FILE_MODIFY" in event_types


def test_ai_assisted_session_profile():
    rng = random.Random(42)
    start_time = datetime.now(timezone.utc)
    events = generate_ai_assisted_session("SES-004", "STU-004", start_time, rng)

    assert len(events) > 0
    event_types = [e["event_type"] for e in events]
    assert "EXTERNAL_SITE_VISIT" in event_types
    assert "CLIPBOARD_COPY" in event_types
    assert "CLIPBOARD_PASTE" in event_types
    
    # Verify AI domain presence in data
    ai_visits = [e for e in events if e["event_type"] == "EXTERNAL_SITE_VISIT"]
    domains = [e["data"]["domain"] for e in ai_visits]
    assert any(d in ["chatgpt.com", "claude.ai", "perplexity.ai"] for d in domains)

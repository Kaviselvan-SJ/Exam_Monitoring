from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class EventType(str, Enum):
    PROCESS_START = "PROCESS_START"
    PROCESS_STARTED = "PROCESS_STARTED"
    PROCESS_STOP = "PROCESS_STOP"
    PROCESS_STOPPED = "PROCESS_STOPPED"
    BLOCKED_APPLICATION_DETECTED = "BLOCKED_APPLICATION_DETECTED"
    APPLICATION_BLOCKED = "APPLICATION_BLOCKED"
    BLOCKED_WEBSITE_ACCESS = "BLOCKED_WEBSITE_ACCESS"
    WEBSITE_BLOCKED = "WEBSITE_BLOCKED"
    WINDOW_ACTIVE = "WINDOW_ACTIVE"
    WINDOW_FOCUS = "WINDOW_FOCUS"
    FILE_CREATE = "FILE_CREATE"
    FILE_MODIFY = "FILE_MODIFY"
    FILE_DELETE = "FILE_DELETE"
    FILE_RENAME = "FILE_RENAME"
    CLIPBOARD_COPY = "CLIPBOARD_COPY"
    CLIPBOARD_PASTE = "CLIPBOARD_PASTE"
    SEARCH_QUERY = "SEARCH_QUERY"
    SEARCH = "SEARCH"
    DOMAIN_VISIT = "DOMAIN_VISIT"
    AI_TOOL_INTERACTION = "AI_TOOL_INTERACTION"
    AI_DOMAIN_INTERACTION = "AI_DOMAIN_INTERACTION"
    TAB_UPDATE = "TAB_UPDATE"
    STUDENT_SUBMITTED = "STUDENT_SUBMITTED"



class EventIngestRequest(BaseModel):
    event_id: str = Field(..., json_schema_extra={"example": "EVT-1234567890ab"})
    timestamp: str = Field(..., json_schema_extra={"example": "2026-08-20T21:00:00.000000+00:00"})
    student_id: str = Field(..., json_schema_extra={"example": "STUDENT-001"})
    session_id: str = Field(..., json_schema_extra={"example": "SES-8a9b0c1d2e3f"})
    event_type: EventType = Field(..., json_schema_extra={"example": "WINDOW_ACTIVE"})
    source: str = Field(..., json_schema_extra={"example": "window_monitor"})
    data: Dict[str, Any] = Field(default_factory=dict)


    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_iso(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("Timestamp must be a non-empty string")
        try:
            if datetime.fromisoformat(v).utcoffset() is None:
                raise ValueError("An explicit UTC offset is required")
            return v
        except Exception as e:
            raise ValueError(f"Invalid ISO 8601 timestamp '{v}': {e}")

    @field_validator("event_id")
    @classmethod
    def validate_event_id_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("event_id cannot be empty")
        return v.strip()


class EventIngestResponse(BaseModel):
    status: str = "success"
    event_id: str
    processed_at: str


class EventListResponse(BaseModel):
    session_id: str
    total_events: int
    events: List[Dict[str, Any]]

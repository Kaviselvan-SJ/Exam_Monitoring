import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict
from pydantic import BaseModel, Field


class EventType(str, Enum):
    # Process events
    PROCESS_START = "PROCESS_START"
    PROCESS_STOP = "PROCESS_STOP"
    BLOCKED_APPLICATION_DETECTED = "BLOCKED_APPLICATION_DETECTED"
    APPLICATION_BLOCKED = "APPLICATION_BLOCKED"


    # Window events
    WINDOW_ACTIVE = "WINDOW_ACTIVE"

    # File events
    FILE_CREATE = "FILE_CREATE"
    FILE_MODIFY = "FILE_MODIFY"
    FILE_DELETE = "FILE_DELETE"
    FILE_RENAME = "FILE_RENAME"

    # Clipboard events
    CLIPBOARD_COPY = "CLIPBOARD_COPY"
    CLIPBOARD_PASTE = "CLIPBOARD_PASTE"


class TelemetryEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: f"EVT-{uuid.uuid4().hex[:12]}")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    student_id: str
    session_id: str
    event_type: EventType
    source: str
    data: Dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert telemetry event to dictionary."""
        return self.model_dump()

    def to_json(self) -> str:
        """Serialize telemetry event to JSON string."""
        return self.model_dump_json()

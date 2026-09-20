import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel

from models.event import TelemetryEvent, EventType

logger = logging.getLogger(__name__)


class ValidationResult(BaseModel):
    """Container for event validation output."""
    is_valid: bool
    event: Optional[TelemetryEvent] = None
    raw_data: Any = None
    errors: List[str] = []


class EventValidator:
    """Validates and normalizes incoming telemetry events using Pydantic and constraints."""

    def __init__(self, max_seen_ids: int = 100000):
        self._seen_event_ids: Set[str] = set()
        self._max_seen_ids = max_seen_ids
        self._lock = threading.Lock()

    def is_id_seen(self, event_id: str) -> bool:
        """Check if event ID has already been processed."""
        with self._lock:
            return event_id in self._seen_event_ids

    def _mark_id_seen(self, event_id: str) -> bool:
        """Mark event ID as seen. Returns True if new, False if duplicate."""
        with self._lock:
            if event_id in self._seen_event_ids:
                return False
            # Prevent unbounded memory growth by clearing half if limit reached
            if len(self._seen_event_ids) >= self._max_seen_ids:
                logger.warning("Event ID cache limit reached. Truncating seen IDs cache.")
                self._seen_event_ids.clear()
            self._seen_event_ids.add(event_id)
            return True

    def validate_timestamp(self, ts_str: str) -> Optional[str]:
        """Validate ISO 8601 timestamp string format and return error string if invalid."""
        if not isinstance(ts_str, str) or not ts_str.strip():
            return "Timestamp must be a non-empty string"
        try:
            # Test ISO format parsing
            dt = datetime.fromisoformat(ts_str)
            return None
        except Exception as e:
            return f"Invalid ISO 8601 timestamp '{ts_str}': {e}"

    def validate(self, raw_input: Any) -> ValidationResult:
        """Validate raw dictionary or TelemetryEvent object against requirements."""
        errors: List[str] = []
        raw_dict: Dict[str, Any] = {}

        # 1. Convert TelemetryEvent or dict to dictionary representation
        if isinstance(raw_input, TelemetryEvent):
            raw_dict = raw_input.to_dict()
        elif isinstance(raw_input, dict):
            raw_dict = dict(raw_input)
        else:
            return ValidationResult(
                is_valid=False,
                raw_data=str(raw_input),
                errors=[f"Input must be dict or TelemetryEvent instance, got {type(raw_input).__name__}"],
            )

        # 2. Check required top-level fields
        required_fields = ["event_id", "timestamp", "student_id", "session_id", "event_type", "source", "data"]
        for field in required_fields:
            if field not in raw_dict or raw_dict[field] is None:
                errors.append(f"Missing required field: '{field}'")

        if errors:
            return ValidationResult(is_valid=False, raw_data=raw_dict, errors=errors)

        # 3. Validate timestamp format
        ts_err = self.validate_timestamp(str(raw_dict.get("timestamp", "")))
        if ts_err:
            errors.append(ts_err)

        # 4. Validate event_type enum value
        event_type_val = raw_dict.get("event_type")
        if hasattr(event_type_val, "value"):
            event_type_str = str(event_type_val.value)
            raw_dict["event_type"] = event_type_str
        else:
            event_type_str = str(event_type_val)

        valid_event_types = {e.value for e in EventType}
        if event_type_str not in valid_event_types:
            errors.append(f"Invalid event_type '{event_type_str}'. Must be one of {sorted(list(valid_event_types))}")


        # 5. Check event_id uniqueness
        event_id_str = str(raw_dict.get("event_id", ""))
        if not event_id_str:
            errors.append("event_id cannot be empty")
        elif not self._mark_id_seen(event_id_str):
            errors.append(f"Duplicate event_id detected: '{event_id_str}'")

        if errors:
            return ValidationResult(is_valid=False, raw_data=raw_dict, errors=errors)

        # 6. Instantiate and validate TelemetryEvent model with Pydantic
        try:
            event = TelemetryEvent(**raw_dict)
            return ValidationResult(is_valid=True, event=event, raw_data=raw_dict, errors=[])
        except Exception as e:
            errors.append(f"Pydantic validation error: {e}")
            return ValidationResult(is_valid=False, raw_data=raw_dict, errors=errors)

    def reset_seen_ids(self) -> None:
        """Clear seen event IDs cache."""
        with self._lock:
            self._seen_event_ids.clear()

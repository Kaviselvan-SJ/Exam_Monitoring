import json
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from core.event_bus import EventBus
from core.event_validator import EventValidator, ValidationResult
from core.statistics import StatisticsTracker
from models.event import TelemetryEvent

logger = logging.getLogger(__name__)


class EventDispatcher:
    """Orchestrates event validation, statistics tracking, and output routing."""

    def __init__(
        self,
        event_bus: EventBus,
        validator: Optional[EventValidator] = None,
        statistics: Optional[StatisticsTracker] = None,
        failed_log_path: Optional[str] = None,
        persist_failures: bool = True,
        capture_event=None,
    ):
        self.event_bus = event_bus
        self.validator = validator or EventValidator()
        self.statistics = statistics or StatisticsTracker()
        
        if failed_log_path:
            self.failed_log_path = os.path.abspath(failed_log_path)
        else:
            self.failed_log_path = os.path.abspath("data/raw/failed_events.jsonl")

        self.persist_failures = persist_failures
        self.capture_event = capture_event
        self.failed_captures = 0
        if persist_failures:
            self._ensure_failed_log_dir()
        self._lock = threading.Lock()

    def _ensure_failed_log_dir(self) -> None:
        """Create directory for failed events log file if missing."""
        dirname = os.path.dirname(self.failed_log_path)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

    def _log_failed_event(self, validation_result: ValidationResult) -> None:
        """Append invalid or malformed event details to failed_events.jsonl."""
        failure_record = {
            "failed_at": datetime.now(timezone.utc).isoformat(),
            "errors": validation_result.errors,
            "raw_data": validation_result.raw_data,
        }
        try:
            line = json.dumps(failure_record, ensure_ascii=False)
            with self._lock:
                with open(self.failed_log_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            logger.warning("Invalid event routed to failed log (%s): %s", self.failed_log_path, validation_result.errors)
        except Exception as e:
            logger.error("Failed to write to failed_events log: %s", e)

    def dispatch(self, raw_event: Any) -> bool:
        """Validate, record statistics, and route an incoming telemetry event."""
        validation_result = self.validator.validate(raw_event)

        if validation_result.is_valid and validation_result.event:
            # Valid event: record stats and publish to thread-safe EventBus
            self.statistics.record_event(validation_result.event)
            if self.capture_event:
                try:
                    self.capture_event(validation_result.event.to_dict())
                    return True
                except Exception:
                    self.failed_captures += 1
                    logger.exception("Could not store captured event %s", validation_result.event.event_id)
                    return False
            published = self.event_bus.publish(validation_result.event)
            if not published:
                logger.warning("Failed to publish valid event %s to EventBus (queue full).", validation_result.event.event_id)
            return published
        else:
            # Invalid event: record in stats and persist to error log
            self.statistics.record_invalid()
            if self.persist_failures:
                self._log_failed_event(validation_result)
            return False

    def get_statistics_summary(self) -> Dict[str, Any]:
        """Return snapshot of statistics metrics."""
        return self.statistics.get_stats_summary()


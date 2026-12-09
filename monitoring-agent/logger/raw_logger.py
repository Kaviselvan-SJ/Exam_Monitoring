import json
import logging
import os
import threading
from typing import Optional, Any
from models.event import TelemetryEvent
from core.event_bus import EventBus

logger = logging.getLogger(__name__)


class RawLogger:
    """Consumes events from EventBus, appends them to a JSONL file, and dispatches to FastAPI backend over HTTP."""

    def __init__(self, log_path: str, event_bus: EventBus, http_dispatcher: Optional[Any] = None,
                 *, persist_local: bool = True):
        self.log_path = os.path.abspath(log_path)
        self.event_bus = event_bus
        self.http_dispatcher = http_dispatcher
        self.failed_deliveries = 0
        self.persist_local = persist_local
        if persist_local:
            self._ensure_directory()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def _ensure_directory(self) -> None:
        """Create directory structure and initialize log file if missing."""
        dirname = os.path.dirname(self.log_path)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)
        if not os.path.exists(self.log_path):
            with open(self.log_path, "a", encoding="utf-8") as f:
                pass  # Touch file


    def append_event(self, event: TelemetryEvent) -> bool:
        """Directly append a single telemetry event to the JSONL log file and dispatch via HTTP."""
        try:
            if self.persist_local:
                with open(self.log_path, "a", encoding="utf-8") as f:
                    f.write(event.to_json() + "\n")

            if self.http_dispatcher:
                event_dict = event.to_dict() if hasattr(event, "to_dict") else dict(event)
                return self.http_dispatcher.dispatch_event(event_dict)
            return True
        except Exception as e:
            logger.error("Failed to append event %s to log file: %s", getattr(event, 'event_id', 'UNKNOWN'), e)
            return False


    def append_raw_line(self, line_str: str) -> bool:
        """Append raw line to log file safely, handling string or dictionary payload."""
        try:
            # Validate JSON if raw string is provided
            if isinstance(line_str, str):
                parsed = json.loads(line_str)
                formatted_line = json.dumps(parsed, ensure_ascii=False)
            else:
                formatted_line = json.dumps(line_str, ensure_ascii=False)

            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(formatted_line + "\n")
            return True
        except Exception as e:
            logger.error("Failed to append raw line to log: %s", e)
            return False

    def _worker_loop(self) -> None:
        """Worker loop that continuously pulls events from EventBus."""
        logger.info("RawLogger worker loop started writing to: %s", self.log_path)
        while not self._stop_event.is_set():
            event = self.event_bus.get_event(block=True, timeout=0.5)
            if event is None:
                continue
            
            if not self.append_event(event):
                self.failed_deliveries += 1
            self.event_bus.task_done()

        # Flush remaining events upon shutdown signal
        while True:
            event = self.event_bus.get_event(block=False)
            if event is None:
                break
            if not self.append_event(event):
                self.failed_deliveries += 1
            self.event_bus.task_done()
        logger.info("RawLogger worker loop stopped cleanly.")

    def start(self) -> None:
        """Start the logger worker thread."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._worker_loop, name="RawLoggerThread", daemon=True)
        self._thread.start()

    def is_alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def stop(self) -> None:
        """Stop the logger worker thread."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

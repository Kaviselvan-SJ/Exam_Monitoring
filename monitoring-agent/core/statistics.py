import logging
import threading
import time
from collections import defaultdict, deque
from typing import Any, Dict
from models.event import TelemetryEvent

logger = logging.getLogger(__name__)


class StatisticsTracker:
    """Thread-safe collector for real-time telemetry event metrics."""

    def __init__(self, window_seconds: float = 60.0):
        self._lock = threading.Lock()
        self._window_seconds = window_seconds
        
        self._total_events: int = 0
        self._invalid_events_count: int = 0
        self._events_per_type: Dict[str, int] = defaultdict(int)
        self._events_per_source: Dict[str, int] = defaultdict(int)
        self._timestamp_history: deque[float] = deque()

    def record_event(self, event: TelemetryEvent) -> None:
        """Record a valid telemetry event in stats."""
        now = time.time()
        event_type_str = event.event_type.value if hasattr(event.event_type, "value") else str(event.event_type)
        source_str = str(event.source)

        with self._lock:
            self._total_events += 1
            self._events_per_type[event_type_str] += 1
            self._events_per_source[source_str] += 1
            self._timestamp_history.append(now)
            self._purge_old_timestamps(now)

    def record_invalid(self) -> None:
        """Increment count of invalid or malformed events."""
        with self._lock:
            self._invalid_events_count += 1

    def _purge_old_timestamps(self, current_time: float) -> None:
        """Remove timestamps older than rolling window_seconds."""
        cutoff = current_time - self._window_seconds
        while self._timestamp_history and self._timestamp_history[0] < cutoff:
            self._timestamp_history.popleft()

    def get_events_per_minute(self) -> int:
        """Calculate number of events recorded in the last rolling window (60 seconds)."""
        now = time.time()
        with self._lock:
            self._purge_old_timestamps(now)
            return len(self._timestamp_history)


    def get_stats_summary(self) -> Dict[str, Any]:
        """Return a snapshot dictionary of current statistics metrics."""
        now = time.time()
        with self._lock:
            self._purge_old_timestamps(now)
            events_per_min = len(self._timestamp_history)
            
            return {
                "total_events": self._total_events,
                "invalid_events_count": self._invalid_events_count,
                "events_per_minute": events_per_min,
                "events_per_type": dict(self._events_per_type),
                "events_per_source": dict(self._events_per_source),
            }

    def reset(self) -> None:
        """Reset all statistics counters."""
        with self._lock:
            self._total_events = 0
            self._invalid_events_count = 0
            self._events_per_type.clear()
            self._events_per_source.clear()
            self._timestamp_history.clear()

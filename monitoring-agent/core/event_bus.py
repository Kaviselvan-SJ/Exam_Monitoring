import logging
import queue
from time import monotonic
from typing import Optional
from models.event import TelemetryEvent

logger = logging.getLogger(__name__)


class EventBus:
    """Thread-safe event queue for decoupling signal monitors from loggers."""

    def __init__(self, maxsize: int = 10000):
        self._maxsize = maxsize
        self._queue: queue.Queue[Optional[TelemetryEvent]] = queue.Queue(maxsize=maxsize)
        self._running = True
        self._dropped_count = 0

    def publish(self, event: TelemetryEvent) -> bool:
        """Publish a telemetry event to the queue."""
        if not self._running:
            return False
        try:
            self._queue.put(event, block=False)
            return True
        except queue.Full:
            self._dropped_count += 1
            logger.warning("EventBus queue is full (%d items). Dropping event: %s", self._maxsize, event.event_id)
            return False

    def get_event(self, block: bool = True, timeout: Optional[float] = 1.0) -> Optional[TelemetryEvent]:
        """Fetch the next event from the queue."""
        try:
            return self._queue.get(block=block, timeout=timeout)
        except queue.Empty:
            return None

    def task_done(self) -> None:
        """Indicate that a formerly enqueued task is complete."""
        try:
            self._queue.task_done()
        except ValueError:
            pass

    def wait_for_idle(self, timeout: float) -> bool:
        deadline = monotonic() + timeout
        with self._queue.all_tasks_done:
            while self._queue.unfinished_tasks:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return False
                self._queue.all_tasks_done.wait(remaining)
            return True

    def qsize(self) -> int:
        """Return current size of queue."""
        return self._queue.qsize()

    def empty(self) -> bool:
        """Check if queue is empty."""
        return self._queue.empty()

    def dropped_count(self) -> int:
        """Return total number of dropped events due to overflow."""
        return self._dropped_count

    def stop(self) -> None:
        """Stop the event bus and put sentinel object to wake up workers."""
        self._running = False
        try:
            self._queue.put(None, block=False)
        except queue.Full:
            pass



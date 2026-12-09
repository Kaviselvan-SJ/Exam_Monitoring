import logging
import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from models.event import TelemetryEvent, EventType
from core.event_bus import EventBus

logger = logging.getLogger(__name__)


class BaseMonitor(ABC):
    """Abstract base class for all signal monitors."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus: EventBus,
        poll_interval: float = 2.0,
        source_name: str = "base_monitor",
        event_dispatcher: Optional[Any] = None,
    ):
        self.student_id = student_id
        self.session_id = session_id
        self.event_bus = event_bus
        self.poll_interval = poll_interval
        self.source_name = source_name
        self.event_dispatcher = event_dispatcher
        self._stop_event = threading.Event()
        self._ready = False
        self._thread: Optional[threading.Thread] = None

    def emit_event(self, event_type: EventType, data: Dict[str, Any]) -> None:
        """Construct and route a TelemetryEvent via EventDispatcher or EventBus."""
        event = TelemetryEvent(
            student_id=self.student_id,
            session_id=self.session_id,
            event_type=event_type,
            source=self.source_name,
            data=data,
        )
        if self.event_dispatcher:
            self.event_dispatcher.dispatch(event)
        else:
            self.event_bus.publish(event)


    @abstractmethod
    def poll_once(self) -> None:
        """Perform a single monitor check. Implemented by subclasses."""
        pass

    def _run_loop(self) -> None:
        """Internal background loop running poll_once periodically."""
        logger.info("Monitor %s starting loop.", self.source_name)
        self.on_start()
        while not self._stop_event.is_set():
            try:
                self.poll_once()
                self._ready = True
            except Exception as e:
                self._ready = False
                logger.error("Error in monitor %s: %s", self.source_name, e, exc_info=True)
            self._stop_event.wait(self.poll_interval)
        
        try:
            self.on_stop()
        except Exception as e:
            logger.error("Error stopping monitor %s: %s", self.source_name, e)
        logger.info("Monitor %s stopped cleanly.", self.source_name)

    def on_start(self) -> None:
        """Hook called when monitor starts."""
        pass

    def on_stop(self) -> None:
        """Hook called when monitor stops."""
        pass

    def start(self) -> None:
        """Start the background monitor thread."""
        self._ready = False
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name=f"MonitorThread-{self.source_name}", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Signal background thread to stop and wait for termination."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def is_ready(self) -> bool:
        return self._ready and self.is_alive() and not self._stop_event.is_set()

    def is_alive(self) -> bool:
        """Check if monitor thread is running."""
        return self._thread.is_alive() if self._thread else False

import json
import logging
import os
import signal
import sys
import time
from random import uniform
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any

from core.event_bus import EventBus
from core.event_validator import EventValidator
from core.statistics import StatisticsTracker
from core.event_dispatcher import EventDispatcher
from logger.raw_logger import RawLogger
from monitors.base_monitor import BaseMonitor
from monitors.process_monitor import ProcessMonitor
from monitors.window_monitor import WindowMonitor
from monitors.file_monitor import FileMonitor
from monitors.clipboard_monitor import ClipboardMonitor


logger = logging.getLogger(__name__)


class MonitoringAgent:
    """Main Agent Controller coordinating configuration, event bus, logger, and signal monitors."""

    @staticmethod
    def heartbeat_delay(deadline: float) -> float:
        return min(uniform(10, 14), max(0, deadline - time.monotonic()))

    @staticmethod
    def online_deadline(admission: dict) -> float:
        end = datetime.fromisoformat(admission["exam_end_time_iso"])
        server = datetime.fromisoformat(admission["server_time_iso"])
        return time.monotonic() + max(0, (end - server).total_seconds())

    @staticmethod
    def align_capture_clock(admission: dict) -> None:
        server = datetime.fromisoformat(admission["server_time_iso"])
        admission["capture_clock_offset"] = (server - datetime.now(timezone.utc)).total_seconds()

    @classmethod
    def for_online_exam(cls, admission: dict, backend_url: str, outbox=None):
        workspace = os.environ.get("EXAM_WORKSPACE") or os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ExamMonitoring", "workspace",
        )
        capture_event = None
        upload_token = admission.get("capture_upload_token")
        if upload_token:
            if "capture_clock_offset" not in admission:
                cls.align_capture_clock(admission)
            if outbox is None:
                from core.capture_outbox import CaptureOutbox
                outbox = CaptureOutbox()
                outbox.start()
            endpoint = backend_url.rstrip("/") + "/events"
            clock_offset = admission.get("capture_clock_offset", 0)

            def capture_event(event):
                observed = datetime.fromisoformat(event["timestamp"])
                event["timestamp"] = (observed + timedelta(seconds=clock_offset)).isoformat()
                outbox.store(endpoint, upload_token, event)

        return cls(config={
            "student_id": admission["student_id"],
            "session_id": admission["session_id"],
            "backend_url": backend_url,
            "blocked_applications": admission.get("blocked_applications", []),
            "enforcement_mode": admission.get("enforcement_mode", "ALERT_ONLY"),
            "capture_clipboard_text": admission.get("capture_clipboard_text") is True,
            "exam_directory": os.path.abspath(workspace),
        }, participation_token=admission["token"], capture_event=capture_event)

    def __init__(self, config_path: str = "", *, config: dict | None = None, participation_token: str = "",
                 capture_event=None):
        self.config_path = os.path.abspath(config_path)
        self.config = config if config is not None else self._load_config()
        
        self.student_id = self.config.get("student_id", "STUDENT-001")
        self.session_id = self.config.get("session_id", "SESSION-001")
        self.poll_interval = float(self.config.get("poll_interval_seconds", 2.0))
        
        # Resolve raw log path relative to agent workspace or current directory
        raw_log = self.config.get("raw_log_path", "data/raw/session_events.jsonl")
        if not os.path.isabs(raw_log):
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            self.raw_log_path = os.path.abspath(os.path.join(base_dir, raw_log))
        else:
            self.raw_log_path = raw_log

        # Resolve exam directory path
        exam_dir = self.config.get("exam_directory", "data/exam_workspace")
        if not os.path.isabs(exam_dir):
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            self.exam_directory = os.path.abspath(os.path.join(base_dir, exam_dir))
        else:
            self.exam_directory = exam_dir


        self.event_bus = EventBus(maxsize=256) if participation_token else EventBus()
        self.validator = EventValidator()
        self.statistics = StatisticsTracker()
        
        # Resolve failed events log path
        failed_log = self.config.get("failed_log_path", "data/raw/failed_events.jsonl")
        if not os.path.isabs(failed_log):
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            self.failed_log_path = os.path.abspath(os.path.join(base_dir, failed_log))
        else:
            self.failed_log_path = failed_log

        from core.http_dispatcher import HTTPEventDispatcher

        backend_url = self.config.get("backend_url", "http://127.0.0.1:8000/api/v1/events")
        if not backend_url.endswith("/events"):
            backend_url = f"{backend_url.rstrip('/')}/events"

        self.http_dispatcher = HTTPEventDispatcher(api_url=backend_url, participation_token=participation_token)
        self.capture_event = capture_event

        self.event_dispatcher = EventDispatcher(
            event_bus=self.event_bus,
            validator=self.validator,
            statistics=self.statistics,
            failed_log_path=self.failed_log_path,
            persist_failures=not participation_token,
            capture_event=capture_event,
        )

        self.raw_logger = RawLogger(log_path=self.raw_log_path, event_bus=self.event_bus,
                                    http_dispatcher=self.http_dispatcher, persist_local=not participation_token)
        self.monitors: List[BaseMonitor] = []
        self._running = False


    def _load_config(self) -> Dict[str, Any]:
        """Load JSON configuration file safely."""
        if not os.path.exists(self.config_path):
            logger.warning("Config file %s not found. Using default values.", self.config_path)
            return {}
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error("Failed to parse config file %s: %s. Using defaults.", self.config_path, e)
            return {}

    def get_statistics(self) -> Dict[str, Any]:
        """Return real-time statistics snapshot."""
        return self.event_dispatcher.get_statistics_summary()

    def _initialize_monitors(self) -> None:
        """Instantiate all 4 signal monitors with isolated configuration."""
        self.monitors = []
        
        # 1. Process Monitor
        try:
            blocked_apps = self.config.get("blocked_applications", [])
            enforcement = self.config.get("enforcement_mode", "ALERT_AND_BLOCK")
            pm = ProcessMonitor(
                student_id=self.student_id,
                session_id=self.session_id,
                event_bus=self.event_bus,
                poll_interval=self.poll_interval,
                event_dispatcher=self.event_dispatcher,
                blocked_applications=blocked_apps,
                enforcement_mode=enforcement,
            )
            self.monitors.append(pm)
        except Exception as e:
            logger.error("Failed to initialize ProcessMonitor: %s", e)


        # 2. Window Monitor
        try:
            wm = WindowMonitor(
                student_id=self.student_id,
                session_id=self.session_id,
                event_bus=self.event_bus,
                poll_interval=self.poll_interval,
                event_dispatcher=self.event_dispatcher,
            )
            self.monitors.append(wm)
        except Exception as e:
            logger.error("Failed to initialize WindowMonitor: %s", e)

        # 3. File Monitor
        try:
            fm = FileMonitor(
                student_id=self.student_id,
                session_id=self.session_id,
                event_bus=self.event_bus,
                exam_directory=self.exam_directory,
                poll_interval=self.poll_interval,
                event_dispatcher=self.event_dispatcher,
            )
            self.monitors.append(fm)
        except Exception as e:
            logger.error("Failed to initialize FileMonitor: %s", e)

        # 4. Clipboard Monitor
        try:
            cm = ClipboardMonitor(
                student_id=self.student_id,
                session_id=self.session_id,
                event_bus=self.event_bus,
                poll_interval=min(self.poll_interval, 0.25),
                capture_text=self.config.get("capture_clipboard_text") is True,
                event_dispatcher=self.event_dispatcher,
            )
            self.monitors.append(cm)
        except Exception as e:
            logger.error("Failed to initialize ClipboardMonitor: %s", e)


    def start(self) -> None:
        """Start raw logger and all configured monitors."""
        logger.info("Starting Monitoring Agent [Student: %s, Session: %s]...", self.student_id, self.session_id)
        self._running = True
        
        # Start Raw Logger
        self.raw_logger.start()

        # Initialize & Start Monitors
        self._initialize_monitors()
        for monitor in self.monitors:
            try:
                monitor.start()
                logger.info("Started monitor: %s", monitor.source_name)
            except Exception as e:
                logger.error("Failed to start monitor %s: %s", getattr(monitor, 'source_name', 'unknown'), e)

        logger.info("Monitoring Agent successfully started with %d active monitors.", len(self.monitors))

    def capture_health(self) -> dict:
        return {
            "ready_sensors": [monitor.source_name for monitor in self.monitors if monitor.is_ready()]
                             if self.raw_logger.is_alive() else [],
            "lost_events": (self.event_bus.dropped_count() + self.raw_logger.failed_deliveries
                            + self.event_dispatcher.failed_captures
                            + self.statistics.get_stats_summary()["invalid_events_count"]),
        }

    def pause_and_drain(self, timeout: float = 10) -> bool:
        for monitor in self.monitors:
            monitor.stop()
        return (not any(monitor.is_alive() for monitor in self.monitors)
                and self.event_bus.wait_for_idle(timeout))

    def resume_capture(self) -> None:
        for monitor in self.monitors:
            if not monitor.is_alive():
                monitor.start()

    def stop(self) -> None:
        """Stop all monitors, flush event bus queue, and terminate logger cleanly."""
        if not self._running:
            return
        logger.info("Stopping Monitoring Agent...")
        self._running = False

        # Stop monitors
        for monitor in self.monitors:
            try:
                monitor.stop()
            except Exception as e:
                logger.error("Error stopping monitor %s: %s", monitor.source_name, e)

        # Stop event bus and raw logger
        self.event_bus.stop()
        self.raw_logger.stop()
        logger.info("Monitoring Agent shutdown complete.")

    def run_forever(self) -> None:
        """Run agent loop until interrupted."""
        self.start()

        def signal_handler(sig, frame):
            logger.info("Interrupt signal received (%s). Initiating agent shutdown...", sig)
            self.stop()
            sys.exit(0)

        try:
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
        except (ValueError, AttributeError):
            pass  # Signal handling may fail on non-main threads in Windows embedded scenarios

        logger.info("Monitoring Agent running. Press Ctrl+C to exit.")
        try:
            while self._running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received. Shutting down.")
            self.stop()

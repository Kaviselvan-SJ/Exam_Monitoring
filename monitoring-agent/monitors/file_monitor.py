import logging
import os
from typing import Optional
from watchdog.events import (
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
)
from watchdog.observers import Observer

from models.event import EventType
from monitors.base_monitor import BaseMonitor

logger = logging.getLogger(__name__)


IGNORED_PATTERNS = ["data/raw", "data/cleaned", "data/features", "data/sessions", ".git", "__pycache__", ".pytest_cache", ".venv", "node_modules", ".gemini", ".idea", ".vscode"]


class ExamFileEventHandler(FileSystemEventHandler):
    """Watchdog event handler mapping filesystem events to telemetry events."""

    def __init__(self, monitor: "FileMonitor", exam_directory: str):
        super().__init__()
        self.monitor = monitor
        self.exam_directory = os.path.abspath(exam_directory)

    def _should_ignore(self, src_path: str) -> bool:
        """Check if modified file path is inside internal log or temporary system folders."""
        norm_path = src_path.replace("\\", "/").lower()
        for pattern in IGNORED_PATTERNS:
            if pattern in norm_path:
                return True
        return False

    def _get_relative_path(self, absolute_path: str) -> str:
        """Compute relative path from exam directory root."""
        try:
            return os.path.relpath(absolute_path, self.exam_directory)
        except ValueError:
            return absolute_path

    def _extract_file_metadata(self, src_path: str) -> dict:
        """Extract filename, extension, and relative path."""
        rel_path = self._get_relative_path(src_path)
        filename = os.path.basename(src_path)
        _, ext = os.path.splitext(filename)
        return {
            "filename": filename,
            "extension": ext,
            "relative_path": rel_path.replace("\\", "/"),
            "absolute_path": os.path.abspath(src_path).replace("\\", "/"),
        }

    def on_created(self, event):
        if event.is_directory or self._should_ignore(event.src_path):
            return
        data = self._extract_file_metadata(event.src_path)
        self.monitor.emit_event(EventType.FILE_CREATE, data)

    def on_modified(self, event):
        if event.is_directory or self._should_ignore(event.src_path):
            return
        data = self._extract_file_metadata(event.src_path)
        self.monitor.emit_event(EventType.FILE_MODIFY, data)

    def on_deleted(self, event):
        if event.is_directory or self._should_ignore(event.src_path):
            return
        data = self._extract_file_metadata(event.src_path)
        self.monitor.emit_event(EventType.FILE_DELETE, data)


    def on_moved(self, event):
        if event.is_directory:
            return
        src_data = self._extract_file_metadata(event.src_path)
        dest_data = self._extract_file_metadata(event.dest_path)
        payload = {
            "filename": src_data["filename"],
            "extension": src_data["extension"],
            "relative_path": src_data["relative_path"],
            "dest_filename": dest_data["filename"],
            "dest_relative_path": dest_data["relative_path"],
        }
        self.monitor.emit_event(EventType.FILE_RENAME, payload)


class FileMonitor(BaseMonitor):
    """Monitors file activity exclusively within the specified examination directory."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus,
        exam_directory: str,
        poll_interval: float = 2.0,
        event_dispatcher = None,
    ):
        super().__init__(
            student_id=student_id,
            session_id=session_id,
            event_bus=event_bus,
            poll_interval=poll_interval,
            source_name="file_monitor",
            event_dispatcher=event_dispatcher,
        )

        self.exam_directory = os.path.abspath(exam_directory)
        self._ensure_exam_directory()
        self._observer: Optional[Observer] = None

    def _ensure_exam_directory(self) -> None:
        """Create exam workspace directory if missing."""
        if not os.path.exists(self.exam_directory):
            os.makedirs(self.exam_directory, exist_ok=True)

    def on_start(self) -> None:
        """Start watchdog observer thread."""
        event_handler = ExamFileEventHandler(self, self.exam_directory)
        self._observer = Observer()
        self._observer.schedule(event_handler, self.exam_directory, recursive=True)
        self._observer.start()
        logger.info("FileMonitor watchdog observer started on directory: %s", self.exam_directory)

    def poll_once(self) -> None:
        """Observer handles events asynchronously via watchdog thread. Poll loop checks status."""
        if self._observer and not self._observer.is_alive():
            logger.warning("FileMonitor observer thread died. Attempting restart...")
            self.on_start()

    def on_stop(self) -> None:
        """Stop watchdog observer thread cleanly."""
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=3.0)
            logger.info("FileMonitor watchdog observer stopped.")

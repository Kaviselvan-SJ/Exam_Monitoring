import logging
import platform
from typing import Optional, Tuple
import psutil

from models.event import EventType
from monitors.base_monitor import BaseMonitor

logger = logging.getLogger(__name__)

IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    try:
        import win32gui
        import win32process
    except ImportError:
        logger.warning("pywin32 is not installed or unavailable on Windows.")
        IS_WINDOWS = False


class WindowMonitor(BaseMonitor):
    """Monitors the active foreground window on Windows and emits WINDOW_ACTIVE events."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus,
        poll_interval: float = 2.0,
        event_dispatcher = None,
    ):
        super().__init__(
            student_id=student_id,
            session_id=session_id,
            event_bus=event_bus,
            poll_interval=poll_interval,
            source_name="window_monitor",
            event_dispatcher=event_dispatcher,
        )

        self._last_window_state: Optional[Tuple[int, str, Optional[str]]] = None

    def _get_active_window_info(self) -> Optional[Tuple[int, str, Optional[str], Optional[int]]]:
        """Fetch active foreground window handle, title, process name, and PID."""
        if not IS_WINDOWS:
            return None

        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return None

            window_title = win32gui.GetWindowText(hwnd) or "Untitled Window"
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            
            process_name = None
            if pid:
                try:
                    proc = psutil.Process(pid)
                    process_name = proc.name()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    process_name = "unknown"

            return hwnd, window_title, process_name, pid
        except Exception as e:
            logger.debug("Error getting active window info: %s", e)
            return None

    def is_ready(self) -> bool:
        return IS_WINDOWS and super().is_ready()

    def poll_once(self) -> None:
        """Poll foreground window state and emit event if window has changed."""
        info = self._get_active_window_info()
        if info is None:
            return

        hwnd, window_title, process_name, pid = info
        current_state = (hwnd, window_title, process_name)

        # Deduplication check: compare with last emitted window state
        if current_state != self._last_window_state:
            self._last_window_state = current_state
            self.emit_event(
                event_type=EventType.WINDOW_ACTIVE,
                data={
                    "window_title": window_title,
                    "process_name": process_name or "unknown",
                    "pid": pid,
                },
            )

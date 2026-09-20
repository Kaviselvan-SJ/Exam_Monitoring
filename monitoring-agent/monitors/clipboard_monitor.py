import ctypes
import logging
import platform
from typing import Optional, Tuple
from models.event import EventType
from monitors.base_monitor import BaseMonitor

logger = logging.getLogger(__name__)

IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    try:
        import win32clipboard
        import win32con
    except ImportError:
        logger.warning("win32clipboard module unavailable on Windows.")
        IS_WINDOWS = False


class ClipboardMonitor(BaseMonitor):
    """Monitors Windows clipboard sequence changes and emits metadata-only telemetry events."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus,
        poll_interval: float = 1.0,
        event_dispatcher = None,
    ):
        super().__init__(
            student_id=student_id,
            session_id=session_id,
            event_bus=event_bus,
            poll_interval=poll_interval,
            source_name="clipboard_monitor",
            event_dispatcher=event_dispatcher,
        )

        self._last_sequence: Optional[int] = None

    def _get_sequence_number(self) -> Optional[int]:
        """Fetch current Windows clipboard sequence number via user32.dll API."""
        if not IS_WINDOWS:
            return None
        try:
            user32 = ctypes.windll.user32
            return user32.GetClipboardSequenceNumber()
        except Exception as e:
            logger.debug("Failed to get clipboard sequence number: %s", e)
            return None

    def _inspect_clipboard_metadata(self) -> Tuple[str, int, str]:
        """Inspect available clipboard format, length, and raw text content."""
        content_type = "unknown"
        content_length = 0
        text_content = ""

        if not IS_WINDOWS:
            return content_type, content_length, text_content

        try:
            win32clipboard.OpenClipboard()
            try:
                # Check for standard text formats
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                    content_type = "unicode_text"
                    data = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                    if data:
                        text_content = str(data)
                        content_length = len(text_content)
                elif win32clipboard.IsClipboardFormatAvailable(win32con.CF_TEXT):
                    content_type = "text"
                    data = win32clipboard.GetClipboardData(win32con.CF_TEXT)
                    if data:
                        text_content = data.decode("utf-8", errors="ignore") if isinstance(data, bytes) else str(data)
                        content_length = len(text_content)
                elif win32clipboard.IsClipboardFormatAvailable(win32con.CF_HDROP):
                    content_type = "file_list"
                    files = win32clipboard.GetClipboardData(win32con.CF_HDROP)
                    if files:
                        text_content = ", ".join(files)
                        content_length = len(files)
                elif win32clipboard.IsClipboardFormatAvailable(win32con.CF_DIB) or win32clipboard.IsClipboardFormatAvailable(win32con.CF_BITMAP):
                    content_type = "bitmap"
                    content_length = 0  # Image format
                    text_content = "[BITMAP IMAGE]"
            finally:
                win32clipboard.CloseClipboard()
        except Exception as e:
            logger.debug("Clipboard locked or error reading clipboard data: %s", e)

        return content_type, content_length, text_content

    def on_start(self) -> None:
        """Set baseline sequence number."""
        self._last_sequence = self._get_sequence_number()
        logger.info("ClipboardMonitor initialized with initial sequence %s.", self._last_sequence)

    def poll_once(self) -> None:
        """Poll clipboard sequence number and emit CLIPBOARD_COPY event on change."""
        current_sequence = self._get_sequence_number()
        if current_sequence is None:
            return

        if self._last_sequence is not None and current_sequence != self._last_sequence:
            self._last_sequence = current_sequence
            content_type, content_length, text_content = self._inspect_clipboard_metadata()
            
            # Emit copy metadata and raw text event
            self.emit_event(
                event_type=EventType.CLIPBOARD_COPY,
                data={
                    "content_type": content_type,
                    "content_length": content_length,
                    "text_content": text_content,
                    "sequence_number": current_sequence,
                },
            )
        elif self._last_sequence is None:
            self._last_sequence = current_sequence


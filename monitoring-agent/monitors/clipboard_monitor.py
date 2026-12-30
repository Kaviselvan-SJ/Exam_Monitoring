import ctypes
import logging
import platform
import re
import psutil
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

CLIPBOARD_EXCERPT_LIMIT = 2000

SENSITIVE_PATTERNS = [
    re.compile(r'(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*'),
    re.compile(r'(?i)(api[_-]?key\s*[:=]\s*)[A-Za-z0-9\-._~+/]+'),
    re.compile(r'(?i)(password\s*[:=]\s*)\S+'),
    re.compile(r'(?i)(secret\s*[:=]\s*)\S+'),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+|sk-[A-Za-z0-9_-]{12,})\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{16,}(?:\.[A-Za-z0-9_-]+)?\b"),
    re.compile(r"(://)[^\s/:@]+:[^\s/@]+@"),
    re.compile(r"(?i)\b((?:passwd|access[_-]?token)\s*[:=]\s*)\S+"),
    re.compile(r'AIza[0-9A-Za-z-_]{35}'),
    re.compile(r'-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]+ PRIVATE KEY-----|\Z)'),
]


def sanitize_sensitive_clipboard(text: str) -> str:
    """Mask high-entropy authentication tokens and passwords to safeguard student privacy."""
    if not text:
        return text
    sanitized = text
    for pattern in SENSITIVE_PATTERNS:
        sanitized = pattern.sub(r'\1[REDACTED_CREDENTIAL]' if pattern.groups > 0 else '[REDACTED_CREDENTIAL]', sanitized)
    return sanitized


class ClipboardMonitor(BaseMonitor):
    """Monitors Windows clipboard sequence changes and emits metadata and optional text excerpts."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus,
        poll_interval: float = 1.0,
        event_dispatcher=None,
        capture_text: bool = False,
    ):
        super().__init__(
            student_id=student_id,
            session_id=session_id,
            event_bus=event_bus,
            poll_interval=poll_interval,
            source_name="clipboard_monitor",
            event_dispatcher=event_dispatcher,
        )

        self.capture_text = capture_text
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

    def _inspect_clipboard_metadata(self) -> Optional[Tuple[str, int, str]]:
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
                        content_length = len(files)
                elif win32clipboard.IsClipboardFormatAvailable(win32con.CF_DIB) or win32clipboard.IsClipboardFormatAvailable(win32con.CF_BITMAP):
                    content_type = "bitmap"
                    content_length = 0  # Image format
            finally:
                win32clipboard.CloseClipboard()
        except Exception as e:
            logger.debug("Clipboard locked or error reading clipboard data: %s", e)
            return None

        return content_type, content_length, text_content if self.capture_text else ""

    def on_start(self) -> None:
        """Set baseline sequence number."""
        self._last_sequence = self._get_sequence_number()
        logger.info("ClipboardMonitor initialized with initial sequence %s.", self._last_sequence)

    def is_ready(self) -> bool:
        return IS_WINDOWS and super().is_ready()

    @staticmethod
    def _clipboard_owner():
        """The process owning the clipboard may be a manager or intermediary."""
        if not IS_WINDOWS:
            return None
        try:
            get_owner = ctypes.windll.user32.GetClipboardOwner
            get_owner.restype = ctypes.c_void_p
            hwnd = get_owner()
            if hwnd:
                pid = ctypes.c_ulong()
                ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
                if pid.value:
                    return psutil.Process(pid.value).name()
        except (OSError, psutil.Error):
            return None

    def poll_once(self) -> None:
        """Poll clipboard sequence number and emit CLIPBOARD_COPY event on change."""
        current_sequence = self._get_sequence_number()
        if current_sequence is None:
            return

        if self._last_sequence is None:
            self._last_sequence = current_sequence
            return
        if current_sequence == self._last_sequence:
            return

        observation = self._inspect_clipboard_metadata()
        owner = self._clipboard_owner() if self.capture_text and observation else None
        if observation is None or self._get_sequence_number() != current_sequence:
            return
        self._last_sequence = current_sequence
        content_type, content_length, text_content = observation
        evidence = {
            "content_type": content_type,
            "content_length": content_length,
            "sequence_number": current_sequence,
        }
        if self.capture_text and content_type in ("unicode_text", "text") and text_content:
            sanitized = sanitize_sensitive_clipboard(text_content.replace("\x00", ""))
            if sanitized:
                if owner:
                    evidence["clipboard_owner"] = owner
                evidence["clipboard_excerpt"] = sanitized[:CLIPBOARD_EXCERPT_LIMIT]
                if len(sanitized) > CLIPBOARD_EXCERPT_LIMIT:
                    evidence["text_truncated"] = True
        self.emit_event(event_type=EventType.CLIPBOARD_COPY, data=evidence)

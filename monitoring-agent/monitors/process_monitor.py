import logging
from uuid import uuid4
from typing import Dict, Set
import psutil
from models.event import EventType
from monitors.base_monitor import BaseMonitor

logger = logging.getLogger(__name__)


SYSTEM_SAFE_ALLOWLIST = {
    "svchost.exe",
    "explorer.exe",
    "lsass.exe",
    "services.exe",
    "winlogon.exe",
    "csrss.exe",
    "smss.exe",
    "dwm.exe",
    "ctfmon.exe",
    "system",
    "idle",
    "python.exe",
    "pythonw.exe",
}


class ProcessMonitor(BaseMonitor):
    """Monitors OS processes, detects prohibited applications, enforces termination, and emits events."""

    def __init__(
        self,
        student_id: str,
        session_id: str,
        event_bus,
        poll_interval: float = 2.0,
        event_dispatcher = None,
        blocked_applications: list = None,
        enforcement_mode: str = "ALERT_AND_BLOCK",
    ):
        super().__init__(
            student_id=student_id,
            session_id=session_id,
            event_bus=event_bus,
            poll_interval=poll_interval,
            source_name="process_monitor",
            event_dispatcher=event_dispatcher,
        )

        self._known_processes: Dict[int, str] = {}
        self._initialized = False
        self._blocked_incidents: dict[tuple[int, str], str] = {}
        self.blocked_applications = [app.lower().strip() for app in (blocked_applications or [])]
        self.enforcement_mode = enforcement_mode

    def set_blocked_applications(self, blocked_list: list, enforcement_mode: str = "ALERT_AND_BLOCK"):
        """Dynamically update restriction rules received from backend."""
        self.blocked_applications = [app.lower().strip() for app in blocked_list if app]
        self.enforcement_mode = enforcement_mode
        logger.info("Updated ProcessMonitor blocked list: %s (Mode: %s)", self.blocked_applications, self.enforcement_mode)

    def _get_current_processes(self) -> Dict[int, str]:
        """Fetch snapshot of currently running processes (PID -> Process Name)."""
        current_map: Dict[int, str] = {}
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                pid = proc.info['pid']
                name = proc.info['name'] or f"PID_{pid}"
                current_map[pid] = name
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return current_map

    def _is_blocked(self, proc_name: str) -> bool:
        name_lower = proc_name.lower()
        if name_lower in SYSTEM_SAFE_ALLOWLIST:
            return False
        return any(name_lower == blocked or name_lower == blocked + ".exe"
                   for blocked in self.blocked_applications if blocked)

    def on_start(self) -> None:
        """Initialize baseline snapshot of running processes."""
        self._known_processes = self._get_current_processes()
        self._initialized = True
        logger.info("ProcessMonitor initialized with %d processes. Blocked apps: %s", len(self._known_processes), self.blocked_applications)

    def poll_once(self) -> None:
        """Compare current running processes with baseline, enforce restrictions, and emit events."""
        current_map = self._get_current_processes()
        current_pids: Set[int] = set(current_map.keys())
        known_pids: Set[int] = set(self._known_processes.keys())

        self._blocked_incidents = {
            (pid, name): incident for (pid, name), incident in self._blocked_incidents.items()
            if current_map.get(pid) == name and self._is_blocked(name)
        }

        # Report each continuous process observation once.
        for pid, proc_name in current_map.items():
            key = (pid, proc_name)
            if self._is_blocked(proc_name) and key not in self._blocked_incidents:
                incident = self._blocked_incidents[key] = uuid4().hex
                logger.warning("BLOCKED APPLICATION DETECTED: %s (PID: %d)", proc_name, pid)
                self.emit_event(
                    event_type=EventType.BLOCKED_APPLICATION_DETECTED,
                    data={
                        "application": proc_name,
                        "incident_id": incident,
                        "process_name": proc_name,
                        "pid": pid,
                        "enforcement_mode": self.enforcement_mode,
                    },
                )

                if self.enforcement_mode in ("ALERT_AND_BLOCK", "BLOCK"):
                    try:
                        p = psutil.Process(pid)
                        if p.name().lower() != proc_name.lower():
                            continue
                        p.kill()
                        logger.info("TERMINATED blocked process: %s (PID: %d)", proc_name, pid)
                        self.emit_event(
                            event_type=EventType.APPLICATION_BLOCKED,
                            data={
                                "application": proc_name,
                                "process_name": proc_name,
                                "pid": pid,
                                "status": "TERMINATION_REQUESTED",
                                "incident_id": incident,
                            },
                        )
                    except Exception as err:
                        logger.error("Failed to terminate process %s (PID: %d): %s", proc_name, pid, err)

        # New processes started
        started_pids = current_pids - known_pids
        for pid in started_pids:
            proc_name = current_map[pid]
            self.emit_event(
                event_type=EventType.PROCESS_START,
                data={
                    "process_name": proc_name,
                    "pid": pid,
                },
            )
            self._known_processes[pid] = proc_name

        # Processes terminated
        stopped_pids = known_pids - current_pids
        for pid in stopped_pids:
            proc_name = self._known_processes.pop(pid, "unknown")
            self.emit_event(
                event_type=EventType.PROCESS_STOP,
                data={
                    "process_name": proc_name,
                    "pid": pid,
                },
            )


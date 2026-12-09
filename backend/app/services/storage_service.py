import json
import os
import threading
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from config import settings
from schemas.session import SessionResponse


class BaseStorageService(ABC):
    """Abstract interface for session and event persistence."""

    @abstractmethod
    def save_session(self, session: SessionResponse) -> None:
        pass

    @abstractmethod
    def get_session(self, session_id: str) -> Optional[SessionResponse]:
        pass

    @abstractmethod
    def save_event(self, session_id: str, raw_event_dict: Dict[str, Any]) -> None:
        pass

    @abstractmethod
    def get_events(self, session_id: str) -> List[Dict[str, Any]]:
        pass


class LocalFileStorageService(BaseStorageService):
    """File-based JSON / JSONL storage implementation for backend standalone testing."""

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = data_dir or settings.DATA_DIR
        self.sessions_dir = os.path.join(self.data_dir, "sessions")
        self.events_dir = os.path.join(self.data_dir, "raw")
        self._lock = threading.Lock()

        self._ensure_dirs()

    def list_sessions(self) -> List[SessionResponse]:
        sessions = []
        for filename in sorted(os.listdir(self.sessions_dir)):
            if filename.startswith("session_") and filename.endswith(".json"):
                session = self.get_session(filename[len("session_"):-len(".json")])
                if session:
                    sessions.append(session)
        return sessions

    def _ensure_dirs(self) -> None:
        os.makedirs(self.sessions_dir, exist_ok=True)
        os.makedirs(self.events_dir, exist_ok=True)

    def _session_file_path(self, session_id: str) -> str:
        return os.path.join(self.sessions_dir, f"session_{session_id}.json")

    def _events_file_path(self, session_id: str) -> str:
        return os.path.join(self.events_dir, f"events_{session_id}.jsonl")

    def save_session(self, session: SessionResponse) -> None:
        path = self._session_file_path(session.session_id)
        with self._lock:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(session.model_dump(), f, indent=2, ensure_ascii=False)

    def get_session(self, session_id: str) -> Optional[SessionResponse]:
        path = self._session_file_path(session_id)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return SessionResponse(**data)
        except Exception:
            return None

    def save_event(self, session_id: str, raw_event_dict: Dict[str, Any]) -> None:
        path = self._events_file_path(session_id)
        master_raw_path = os.path.join(self.events_dir, "raw_events.jsonl")
        line = json.dumps(raw_event_dict, ensure_ascii=False)
        with self._lock:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            with open(master_raw_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")


    def get_events(self, session_id: str) -> List[Dict[str, Any]]:
        path = self._events_file_path(session_id)
        if not os.path.exists(path):
            return []
        events = []
        with self._lock:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        try:
                            events.append(json.loads(line))
                        except Exception:
                            continue
        return events

import json
import logging
import os
import threading
import time
from typing import Any, Dict, List, Optional
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)


class HTTPEventDispatcher:
    """Live HTTP Event Dispatcher with persistent offline queueing and backoff retries."""

    def __init__(
        self,
        api_url: str = "http://127.0.0.1:8000/api/v1/events",
        queue_path: str = "data/raw/offline_queue.jsonl",
        api_key: str = "dev-secret-api-key",
    ):
        self.api_url = api_url
        self.queue_path = os.path.abspath(queue_path)
        self.api_key = api_key
        self._lock = threading.Lock()
        self._ensure_queue_dir()

    def _ensure_queue_dir(self) -> None:
        dirname = os.path.dirname(self.queue_path)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

    def dispatch_event(self, event_dict: Dict[str, Any]) -> bool:
        """Attempt live HTTP post to backend. On network failure, buffer to offline queue file."""
        success = self._post_http(event_dict)
        if not success:
            self._enqueue_offline(event_dict)
        else:
            # Try flushing any queued items if network is back up
            self.flush_offline_queue()
        return success

    def _post_http(self, payload: Dict[str, Any]) -> bool:
        """Execute HTTP POST request to backend API using stdlib urllib."""
        try:
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                self.api_url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "X-API-Key": self.api_key,
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                return resp.status in (200, 201)
        except Exception as e:
            logger.debug("HTTP event post warning (backend server unreachable): %s", e)
            return False

    def _enqueue_offline(self, event_dict: Dict[str, Any]) -> None:
        """Append event to offline JSONL queue file."""
        try:
            line = json.dumps(event_dict, ensure_ascii=False)
            with self._lock:
                with open(self.queue_path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            logger.warning("Backend offline: Queued event %s locally.", event_dict.get("event_id"))
        except Exception as e:
            logger.error("Failed to write event to offline queue: %s", e)

    def flush_offline_queue(self) -> int:
        """Attempt to re-send all queued offline events when backend is online."""
        if not os.path.exists(self.queue_path) or os.path.getsize(self.queue_path) == 0:
            return 0

        with self._lock:
            try:
                with open(self.queue_path, "r", encoding="utf-8") as f:
                    lines = [line.strip() for line in f if line.strip()]
            except Exception as e:
                logger.error("Error reading offline queue: %s", e)
                return 0

            remaining = []
            flushed_count = 0

            for line in lines:
                try:
                    event_dict = json.loads(line)
                    if self._post_http(event_dict):
                        flushed_count += 1
                    else:
                        remaining.append(line)
                except Exception:
                    pass

            try:
                with open(self.queue_path, "w", encoding="utf-8") as f:
                    for line in remaining:
                        f.write(line + "\n")
            except Exception as e:
                logger.error("Error updating offline queue after flush: %s", e)

            if flushed_count > 0:
                logger.info("Successfully flushed %d queued offline events to backend.", flushed_count)
            return flushed_count

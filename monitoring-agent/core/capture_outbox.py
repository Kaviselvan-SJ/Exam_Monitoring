"""Store captured evidence before attempting delivery to the exam server."""

import json
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import Event, Thread
from time import time
from urllib.error import HTTPError
from urllib.request import Request

from core.online_http import open_online_request

logger = logging.getLogger(__name__)


def protect(data: bytes) -> bytes:
    if os.name == "nt":
        import win32crypt
        return win32crypt.CryptProtectData(data, "Exam monitoring evidence", None, None, None, 1)
    return data


def unprotect(data: bytes) -> bytes:
    if os.name == "nt":
        import win32crypt
        return win32crypt.CryptUnprotectData(data, None, None, None, 1)[1]
    return data


class CaptureOutbox:
    def __init__(self, path=None):
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state")
        self.path = Path(path) if path else root / "ExamMonitoring" / "capture" / "outbox.sqlite3"
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        self._wake = Event()
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS capture (
                event_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, envelope BLOB NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0, retry_at REAL NOT NULL DEFAULT 0,
                rejection INTEGER
            )""")

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def store(self, endpoint, token, event):
        envelope = protect(json.dumps({"endpoint": endpoint, "token": token, "event": event}).encode())
        with closing(self._connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO capture (event_id, session_id, envelope) VALUES (?, ?, ?)",
                       (event["event_id"], event["session_id"], envelope))
        self._wake.set()

    def counts(self, session_id=None):
        sql = "SELECT count(*), count(rejection) FROM capture"
        with closing(self._connect()) as db:
            if session_id is None:
                return db.execute(sql).fetchone()
            return db.execute(sql + " WHERE session_id = ?", (session_id,)).fetchone()

    @staticmethod
    def _send(envelope, event_id):
        request = Request(envelope["endpoint"] + "/capture", method="POST",
                          data=json.dumps(envelope["event"]).encode(), headers={
                              "Content-Type": "application/json",
                              "Authorization": f'Bearer {envelope["token"]}',
                          })
        with open_online_request(request, timeout=3) as response:
            receipt = json.load(response)
        if receipt.get("event_id") != event_id or receipt.get("status") not in {"success", "duplicate"}:
            raise ValueError("Invalid capture receipt")

    def flush(self):
        with closing(self._connect()) as db:
            rows = db.execute("""SELECT event_id, envelope, attempts FROM capture
                WHERE rejection IS NULL AND retry_at <= ? ORDER BY rowid LIMIT 50""", (time(),)).fetchall()
            for event_id, payload, attempts in rows:
                try:
                    self._send(json.loads(unprotect(payload)), event_id)
                except HTTPError as error:
                    with db:
                        if error.code in (400, 401, 403, 409, 422):
                            db.execute("UPDATE capture SET rejection = ? WHERE event_id = ?", (error.code, event_id))
                        else:
                            self._defer(db, event_id, attempts)
                    if error.code >= 500 or error.code in (404, 408, 429):
                        return False
                except (OSError, ValueError):
                    with db:
                        self._defer(db, event_id, attempts)
                    return False
                else:
                    with db:
                        db.execute("DELETE FROM capture WHERE event_id = ?", (event_id,))
        return len(rows) == 50

    @staticmethod
    def _defer(db, event_id, attempts):
        db.execute("UPDATE capture SET attempts = attempts + 1, retry_at = ? WHERE event_id = ?",
                   (time() + min(60, 2 ** min(attempts, 6)), event_id))

    def start(self):
        Thread(target=self.run, name="CaptureUpload", daemon=True).start()

    def run(self):
        while True:
            self._wake.clear()
            try:
                if self.flush():
                    continue
            except Exception:
                logger.exception("Could not process the local capture queue")
            self._wake.wait(3)

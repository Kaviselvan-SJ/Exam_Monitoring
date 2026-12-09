import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from models.domain import SessionStatus
from schemas.event import EventIngestRequest, EventIngestResponse
from schemas.session import SessionResponse, SessionStartRequest, SessionEndRequest
from services.storage_service import BaseStorageService, LocalFileStorageService
from repositories.session_repository import SessionRepository
from utils.exceptions import SessionNotFoundException, SessionAlreadyEndedException

logger = logging.getLogger(__name__)


class SessionService:
    """Business logic service managing session lifecycle and event ingestion with dual persistence (DB + JSONL)."""

    def __init__(
        self,
        storage_service: Optional[BaseStorageService] = None,
        db_session: Optional[Session] = None,
    ):
        self.storage = storage_service or LocalFileStorageService()
        self.db = db_session
        self.repo = SessionRepository(self.db) if self.db is not None else None

    def start_session(self, req: SessionStartRequest) -> SessionResponse:
        session_id = f"SES-{uuid.uuid4().hex[:12]}"
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()

        session = SessionResponse(
            session_id=session_id,
            student_id=req.student_id,
            exam_id=req.exam_id,
            status=SessionStatus.ACTIVE,
            start_time=now_iso,
            metadata=req.metadata or {},
        )

        # 1. Dual Persistence: Raw file log
        self.storage.save_session(session)

        # 2. Dual Persistence: PostgreSQL Database Repository
        if self.repo:
            try:
                self.repo.create_session(
                    session_id=session_id,
                    student_id=req.student_id,
                    exam_id=req.exam_id,
                    start_time=now_dt,
                    metadata=req.metadata or {},
                )
            except Exception as e:
                logger.warning("DB session creation fallback error: %s", e)

        return SessionResponse(**session.model_dump())

    def end_session(self, req: SessionEndRequest) -> SessionResponse:
        session = self.storage.get_session(req.session_id)
        if not session and self.repo:
            db_session = self.repo.get_session(req.session_id)
            if db_session:
                session = SessionResponse(
                    session_id=db_session.session_id,
                    student_id=db_session.student_id,
                    exam_id=db_session.exam_id,
                    status=SessionStatus(db_session.status),
                    start_time=db_session.start_time.isoformat(),
                    end_time=db_session.end_time.isoformat() if db_session.end_time else None,
                    event_count=db_session.event_count,
                    metadata=db_session.session_metadata or {},
                )

        if not session:
            raise SessionNotFoundException(req.session_id)

        if session.status == SessionStatus.COMPLETED:
            raise SessionAlreadyEndedException(req.session_id)

        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat()
        session.status = SessionStatus.COMPLETED
        session.end_time = now_iso
        if req.reason:
            session.metadata["end_reason"] = req.reason

        # 1. Dual Persistence: File storage
        self.storage.save_session(session)

        # 2. Dual Persistence: DB Repository
        if self.repo:
            try:
                self.repo.end_session(req.session_id, now_dt, req.reason)
            except Exception as e:
                logger.warning("DB session end fallback error: %s", e)

        return SessionResponse(**session.model_dump())

    def get_session(self, session_id: str) -> SessionResponse:
        session = self.storage.get_session(session_id)
        if not session and self.repo:
            db_session = self.repo.get_session(session_id)
            if db_session:
                session = SessionResponse(
                    session_id=db_session.session_id,
                    student_id=db_session.student_id,
                    exam_id=db_session.exam_id,
                    status=SessionStatus(db_session.status),
                    start_time=db_session.start_time.isoformat(),
                    end_time=db_session.end_time.isoformat() if db_session.end_time else None,
                    event_count=db_session.event_count,
                    metadata=db_session.session_metadata or {},
                )
        if not session:
            raise SessionNotFoundException(session_id)
        return SessionResponse(**session.model_dump())

    def ingest_event(self, event_req: EventIngestRequest) -> EventIngestResponse:
        session = self.storage.get_session(event_req.session_id)
        if not session and self.repo:
            db_sess = self.repo.get_session(event_req.session_id)
            if db_sess:
                session = SessionResponse(
                    session_id=db_sess.session_id,
                    student_id=db_sess.student_id,
                    exam_id=db_sess.exam_id,
                    status=SessionStatus(db_sess.status),
                    start_time=db_sess.start_time.isoformat(),
                    event_count=db_sess.event_count,
                    metadata=db_sess.session_metadata or {},
                )

        if not session:
            raise SessionNotFoundException(event_req.session_id)

        # Do NOT modify raw event payload
        raw_payload = event_req.model_dump()

        # 1. Dual Persistence: Raw JSONL log file
        self.storage.save_event(event_req.session_id, raw_payload)
        session.event_count += 1
        self.storage.save_session(session)

        # 2. Dual Persistence: PostgreSQL Database Repository
        if self.repo:
            try:
                dt_ts = datetime.fromisoformat(event_req.timestamp)
                self.repo.save_event(
                    event_id=event_req.event_id,
                    session_id=event_req.session_id,
                    timestamp=dt_ts,
                    event_type=event_req.event_type.value if hasattr(event_req.event_type, 'value') else str(event_req.event_type),
                    source=event_req.source,
                    data=event_req.data,
                )
            except Exception as e:
                logger.warning("DB event save error: %s", e)

        now_iso = datetime.now(timezone.utc).isoformat()
        return EventIngestResponse(
            status="success",
            event_id=event_req.event_id,
            processed_at=now_iso,
        )

    def get_session_events(self, session_id: str) -> List[Dict[str, Any]]:
        session = self.storage.get_session(session_id)
        if not session and self.repo:
            db_sess = self.repo.get_session(session_id)
            if db_sess:
                session = True

        if not session:
            raise SessionNotFoundException(session_id)

        # Retrieve events from DB if available, otherwise file storage
        if self.repo:
            db_events = self.repo.get_session_events(session_id)
            if db_events:
                return [
                    {
                        "event_id": e.event_id,
                        "session_id": e.session_id,
                        "timestamp": e.timestamp.isoformat(),
                        "event_type": e.event_type,
                        "source": e.source,
                        "data": e.data,
                    }
                    for e in db_events
                ]

        return self.storage.get_events(session_id)


default_session_service = SessionService()


def get_session_service() -> SessionService:
    """FastAPI dependency provider for SessionService."""
    try:
        from db.session import get_db
        db_gen = get_db()
        db = next(db_gen)
        return SessionService(db_session=db)
    except Exception as e:
        logger.warning("Could not initialize DB session for service, using default fallback: %s", e)
        return default_session_service


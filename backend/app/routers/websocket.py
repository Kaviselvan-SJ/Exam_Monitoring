import asyncio
from hashlib import sha256

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from config import settings
from db.session import SessionLocal
from repositories.exam_session_repository import ExamSessionRepository
from services.notifications import BATCH_SIZE, read_notifications
from utils.security import authenticate_staff, can_access_exam

router = APIRouter(tags=["WebSocket Notifications"])
POLL_INTERVAL = 1.5
SEND_TIMEOUT = 5


def start_subscription(token, session_reference, after):
    with SessionLocal() as db:
        try:
            user = authenticate_staff(token, db)
            session_id = None
            if session_reference:
                exam = ExamSessionRepository(db).get_by_code_or_id(session_reference)
                if exam is None or not can_access_exam(user, exam, db):
                    return None
                session_id = exam.session_id
            return session_id, read_notifications(db, token, session_id, after)
        except HTTPException:
            return None


def poll_subscription(token, session_id, after):
    with SessionLocal() as db:
        try:
            return read_notifications(db, token, session_id, after)
        except HTTPException:
            return None


@router.websocket("/ws/notifications")
async def websocket_notifications_endpoint(websocket: WebSocket, session_id: str | None = None,
                                           after: str | None = None):
    origin = websocket.headers.get("origin")
    scheme = "https" if websocket.url.scheme == "wss" else "http"
    if origin and origin != f"{scheme}://{websocket.url.netloc}" and origin not in settings.CORS_ORIGINS:
        await websocket.close(code=1008)
        return
    protocols = websocket.scope.get("subprotocols", [])
    if (len(protocols) != 2 or protocols[0] != "exam-monitoring"
            or (after is not None and (len(after) > 18 or not after.isascii() or not after.isdecimal()))):
        await websocket.close(code=1008)
        return
    token = protocols[1]
    initial = await run_in_threadpool(start_subscription, token, session_id, int(after) if after else None)
    if initial is None or initial[1] is None:
        await websocket.close(code=1008)
        return
    session_id, next_batch = initial
    previous_scope = None
    previous_cursor = None
    previous_caught_up = None
    await websocket.accept(subprotocol="exam-monitoring")
    try:
        while True:
            scope, cursor, events = next_batch
            if scope != previous_scope:
                scope_key = sha256("\0".join(scope).encode()).hexdigest()
                await asyncio.wait_for(websocket.send_json({"type": "scope", "scope": scope_key}), SEND_TIMEOUT)
                previous_scope = scope
            for event in events:
                await asyncio.wait_for(websocket.send_json(event), SEND_TIMEOUT)
            caught_up = len(events) < BATCH_SIZE
            if cursor != previous_cursor or caught_up != previous_caught_up:
                await asyncio.wait_for(websocket.send_json({
                    "type": "checkpoint", "cursor": str(cursor), "caught_up": caught_up,
                }), SEND_TIMEOUT)
                previous_cursor = cursor
                previous_caught_up = caught_up
            loop = asyncio.get_running_loop()
            deadline = loop.time() + POLL_INTERVAL
            while (remaining := deadline - loop.time()) > 0:
                try:
                    message = await asyncio.wait_for(websocket.receive_text(), remaining)
                except TimeoutError:
                    break
                if message == "ping":
                    await asyncio.wait_for(websocket.send_json({"type": "pong"}), SEND_TIMEOUT)
            next_batch = await run_in_threadpool(poll_subscription, token, session_id, cursor)
            if next_batch is None:
                await websocket.close(code=1008)
                return
    except WebSocketDisconnect:
        pass
    except TimeoutError:
        await websocket.close(code=1013)

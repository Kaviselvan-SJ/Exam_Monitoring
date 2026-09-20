import json
import logging
from typing import Dict, List, Optional, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket Notifications"])


class ConnectionManager:
    """Manages active WebSocket connections from faculty/staff dashboards."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.session_subscriptions: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, session_id: Optional[str] = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if session_id:
            if session_id not in self.session_subscriptions:
                self.session_subscriptions[session_id] = set()
            self.session_subscriptions[session_id].add(websocket)
        logger.info(f"WebSocket client connected. Total active connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        for s_id, subscribers in list(self.session_subscriptions.items()):
            if websocket in subscribers:
                subscribers.remove(websocket)
                if not subscribers:
                    del self.session_subscriptions[s_id]
        logger.info("WebSocket client disconnected.")

    async def broadcast_event(self, event_data: dict, target_session_id: Optional[str] = None):
        """Broadcast real-time alert event to connected dashboard clients."""
        message = json.dumps(event_data)
        # Determine global listeners (connected without a specific session filter)
        session_specific_ws = set()
        for subscribers in self.session_subscriptions.values():
            session_specific_ws.update(subscribers)
        global_listeners = set(self.active_connections) - session_specific_ws

        if target_session_id and target_session_id in self.session_subscriptions:
            targets = self.session_subscriptions[target_session_id].union(global_listeners)
        else:
            targets = set(self.active_connections)

        disconnected = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception as e:
                logger.warning(f"Error sending WebSocket message: {e}")
                disconnected.append(ws)

        for ws in disconnected:
            self.disconnect(ws)


notifier_manager = ConnectionManager()


@router.websocket("/ws/notifications")
async def websocket_notifications_endpoint(websocket: WebSocket, session_id: Optional[str] = None):
    """WebSocket endpoint for staff dashboard live telemetry notifications."""
    await notifier_manager.connect(websocket, session_id)
    try:
        while True:
            # Keep connection alive & listen for optional client pings/messages
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        notifier_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
        notifier_manager.disconnect(websocket)

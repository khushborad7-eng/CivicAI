"""WebSocket real-time connection manager and notification dispatcher."""

import json
from typing import Any, Dict, Set
from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import NotificationType
from app.models.system import AuditLog, Notification, NotificationPreference


class ConnectionManager:
    """Manages active WebSocket clients for live issue and notification updates."""

    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)

    async def broadcast(self, event: str, payload: Dict[str, Any]) -> None:
        message = json.dumps({"event": event, "data": payload})
        dead: Set[WebSocket] = set()
        for conn in list(self.active_connections):
            try:
                await conn.send_text(message)
            except Exception:
                dead.add(conn)
        for d in dead:
            self.active_connections.discard(d)


ws_manager = ConnectionManager()


def create_notification(
    db: Session,
    user_id: str,
    notification_type: NotificationType,
    title: str,
    message: str,
    issue_id: str = None,
) -> Notification:
    """Create in-app notification and record honest external channel status (without faking delivery)."""
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user_id).first()
    channel_status = {
        "in_app": "delivered" if (pref is None or pref.in_app_enabled) else "muted_by_user",
        "email": "ready" if settings.SMTP_HOST else "skipped_provider_unconfigured",
        "sms": "ready" if settings.TWILIO_ACCOUNT_SID else "skipped_provider_unconfigured",
        "whatsapp": "ready" if settings.WHATSAPP_API_TOKEN else "skipped_provider_unconfigured",
    }
    notif = Notification(
        user_id=user_id,
        issue_id=issue_id,
        notification_type=notification_type,
        title=title,
        message=message,
        channel_status_json=json.dumps(channel_status),
    )
    db.add(notif)
    db.flush()
    return notif


def log_audit(
    db: Session,
    actor_user_id: str,
    action: str,
    resource_type: str,
    resource_id: str = None,
    details: Dict[str, Any] = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=json.dumps(details or {}),
        )
    )

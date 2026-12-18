"""Health Check and WebSocket Real-Time Updates endpoint."""

from pathlib import Path
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.services.notifications import ws_manager

health_router = APIRouter(prefix="/health", tags=["Health"])
ws_router = APIRouter(prefix="/ws", tags=["WebSocket"])


@health_router.get("")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    postgis_active = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
        if settings.is_postgres and settings.USE_POSTGIS:
            res = db.execute(text("SELECT PostGIS_Version()")).scalar()
            postgis_active = bool(res)
    except Exception:
        db_ok = False

    weights_present = Path(settings.YOLO_WEIGHTS_PATH).is_file()
    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "database_connected": db_ok,
        "database_dialect": "postgresql" if settings.is_postgres else "sqlite",
        "postgis_active": postgis_active,
        "ai_vision_mode": "yolo_weights_loaded" if weights_present else "demo_fallback_mode",
        "llm_provider": settings.LLM_PROVIDER,
    }


@ws_router.websocket("/issues")
async def issues_websocket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

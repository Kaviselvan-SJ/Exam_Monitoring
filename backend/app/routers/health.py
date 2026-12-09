from datetime import datetime, timezone
from fastapi import APIRouter
from config import settings
from schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="API Health Check")
async def health_check():
    """Return health status and API version timestamp."""
    return HealthResponse(
        status="ok",
        version=settings.VERSION,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/ready")
def readiness():
    from alembic.migration import MigrationContext
    from fastapi import HTTPException
    from sqlalchemy.exc import SQLAlchemyError
    from db.session import engine

    try:
        with engine.connect() as connection:
            ready = MigrationContext.configure(connection).get_current_heads() == ("006_clipboard_evidence",)
    except SQLAlchemyError:
        ready = False
    if not ready:
        raise HTTPException(status_code=503, detail="Database or schema unavailable")
    return {"status": "ready"}

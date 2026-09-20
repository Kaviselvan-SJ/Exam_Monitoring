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

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from math import isclose
from config import settings
from schemas.common import HealthResponse
from services.analysis_service import default_analysis_service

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


@router.get("/health/ml", summary="Run a synthetic session through the loaded analysis pipeline")
def model_health():
    # Fixed, in-memory events only. This route never reads or writes student records.
    events = [
        {
            "event_id": f"probe-{index}", "session_id": "probe", "student_id": "probe",
            "timestamp": f"2026-01-01T00:00:{index:02d}Z", "event_type": "WINDOW_ACTIVE",
            "source": "window_monitor", "data": {"window_title": title},
        }
        for index, title in enumerate(("Editor", "Terminal", "Editor"))
    ]
    result = default_analysis_service.analyze_session_events("probe", "probe", events)
    probabilities = result["ml_probabilities"] or {}
    if (result["ml_status"] != "AVAILABLE"
            or result["features"].get("context_switch_count") != 2
            or result["ml_predicted_label"] not in probabilities
            or not isclose(sum(probabilities.values()), 1.0, abs_tol=1e-6)
            or result["risk_score"] is None or not 0 <= result["risk_score"] <= 1):
        raise HTTPException(status_code=503, detail="Model analysis unavailable")
    return {
        "status": "ready",
        "classifier": type(default_analysis_service.inference_engine.model).__name__,
        "model_version": result["model_version"],
        "synthetic_prediction": result["ml_predicted_label"],
        "synthetic_risk_score": result["risk_score"],
    }

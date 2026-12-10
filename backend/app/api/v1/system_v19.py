from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.events import event_bus
from app.core.logging import metrics_collector
from app.core.security import require_roles
from app.models.user import User, UserRole

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health/live")
def liveness_probe():
    """Lightweight liveness check confirming the FastAPI process responds."""
    return {
        "status": "alive",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/health/ready")
def readiness_probe(db: Session = Depends(get_db)):
    """Readiness probe verifying database connectivity."""
    settings = get_settings()
    db_ok = False
    db_error: str | None = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = str(exc)

    payload = {
        "status": "ready" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "checks": {
            "database": "ok" if db_ok else f"error: {db_error}",
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)


@router.get("/metrics")
def get_runtime_metrics(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Return in-memory HTTP telemetry and registered domain event topics (Super Admin only)."""
    snapshot = metrics_collector.snapshot()
    snapshot["event_topics"] = event_bus.registered_topics()
    return snapshot

import time
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.events import event_bus
from app.core.logging import metrics_collector
from app.core.security import require_roles
from app.models.challenge import Challenge, Submission
from app.models.platform import FeatureFlag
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
    t0 = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = str(exc)
    db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    payload = {
        "status": "ready" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "checks": {
            "database": "ok" if db_ok else f"error: {db_error}",
            "db_latency_ms": db_latency_ms,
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


@router.get("/version")
def get_system_version(db: Session = Depends(get_db)):
    settings = get_settings()
    enabled_flags = int(
        db.scalar(select(func.count(FeatureFlag.id)).where(FeatureFlag.enabled.is_(True))) or 0
    )
    dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    return {
        "app": settings.APP_NAME,
        "app_env": settings.APP_ENV,
        "db_dialect": dialect,
        "enabled_feature_flags": enabled_flags,
    }


@router.get("/diagnostics")
def get_system_diagnostics(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    t0 = time.perf_counter()
    db.execute(text("SELECT 1"))
    db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "db_latency_ms": db_latency_ms,
        "users_count": int(db.scalar(select(func.count(User.id))) or 0),
        "challenges_count": int(db.scalar(select(func.count(Challenge.id))) or 0),
        "submissions_count": int(db.scalar(select(func.count(Submission.id))) or 0),
        "runtime": metrics_collector.snapshot(),
    }

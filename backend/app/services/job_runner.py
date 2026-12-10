from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.idempotency import BackgroundJob

logger = get_logger("job_runner")

_JOB_HANDLERS: dict[str, Callable[[Session, dict[str, Any]], dict[str, Any]]] = {}


def register_job_handler(
    job_type: str,
    handler: Callable[[Session, dict[str, Any]], dict[str, Any]],
) -> None:
    _JOB_HANDLERS[job_type] = handler


def _default_echo_handler(_db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("force_fail"):
        raise RuntimeError("Simulated background job failure")
    return {"processed": True, "echo": payload}


register_job_handler("analytics.export", _default_echo_handler)
register_job_handler("maintenance.echo", _default_echo_handler)


def enqueue_job(
    db: Session,
    *,
    job_type: str,
    payload: dict[str, Any],
    created_by_id: int,
    max_attempts: int = 3,
) -> BackgroundJob:
    job = BackgroundJob(
        job_type=job_type,
        payload=payload,
        status="queued",
        attempts=0,
        max_attempts=max_attempts,
        created_by_id=created_by_id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def execute_job_with_retry(db: Session, job: BackgroundJob) -> BackgroundJob:
    """Execute a background job once, updating retry backoff or dead-lettering on exhaustion."""
    if job.status in {"succeeded", "dead_letter"}:
        return job

    handler = _JOB_HANDLERS.get(job.job_type, _default_echo_handler)
    job.attempts += 1
    job.status = "running"
    db.commit()

    try:
        result = handler(db, job.payload or {})
        job.status = "succeeded"
        job.result_payload = result
        job.last_error = ""
        job.completed_at = datetime.now(UTC)
    except Exception as exc:
        job.last_error = str(exc)
        logger.warning("Background job %s attempt %s/%s failed: %s", job.id, job.attempts, job.max_attempts, exc)
        if job.attempts >= job.max_attempts:
            job.status = "dead_letter"
            job.completed_at = datetime.now(UTC)
        else:
            backoff_seconds = 2 ** job.attempts
            job.status = "retry_pending"
            job.next_retry_at = datetime.now(UTC) + timedelta(seconds=backoff_seconds)

    db.commit()
    db.refresh(job)
    return job

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.idempotency import BackgroundJob
from app.models.user import User, UserRole
from app.services.job_runner import enqueue_job, execute_job_with_retry

router = APIRouter(prefix="/jobs", tags=["Background Jobs & Reliability"])


class JobEnqueueRequest(BaseModel):
    job_type: str = Field(min_length=2, max_length=80)
    payload: dict = Field(default_factory=dict)
    max_attempts: int = Field(default=3, ge=1, le=10)


@router.post("/enqueue", status_code=status.HTTP_201_CREATED)
def enqueue_background_job(
    body: JobEnqueueRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = enqueue_job(
        db,
        job_type=body.job_type,
        payload=body.payload,
        created_by_id=current_user.id,
        max_attempts=body.max_attempts,
    )
    return {
        "id": job.id,
        "job_type": job.job_type,
        "status": job.status,
        "attempts": job.attempts,
        "max_attempts": job.max_attempts,
    }


@router.get("/my")
def list_my_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jobs = db.scalars(
        select(BackgroundJob)
        .where(BackgroundJob.created_by_id == current_user.id)
        .order_by(BackgroundJob.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": j.id,
            "job_type": j.job_type,
            "status": j.status,
            "attempts": j.attempts,
            "max_attempts": j.max_attempts,
            "last_error": j.last_error,
            "result_payload": j.result_payload,
        }
        for j in jobs
    ]


@router.post("/{job_id}/run")
def run_background_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(BackgroundJob, job_id)
    if not job or (job.created_by_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    updated = execute_job_with_retry(db, job)
    return {
        "id": updated.id,
        "status": updated.status,
        "attempts": updated.attempts,
        "last_error": updated.last_error,
        "result_payload": updated.result_payload,
    }


@router.get("/admin/dead-letter")
def list_dead_letter_jobs(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    jobs = db.scalars(
        select(BackgroundJob)
        .where(BackgroundJob.status == "dead_letter")
        .order_by(BackgroundJob.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": j.id,
            "job_type": j.job_type,
            "attempts": j.attempts,
            "last_error": j.last_error,
            "created_by_id": j.created_by_id,
        }
        for j in jobs
    ]

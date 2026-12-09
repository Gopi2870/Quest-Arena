from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, Submission, SubmissionStatus
from app.models.challenge_ext import ExecutionJobStatus, SubmissionExecutionJob
from app.models.user import User
from app.services.coding_sandbox import LANGUAGE_REGISTRY, evaluate_coding_submission

router = APIRouter(prefix="/coding", tags=["Coding Execution"])
MAX_JOB_RETRIES = 3


@router.get("/languages")
def list_supported_languages():
    return [
        {"id": key, **meta}
        for key, meta in LANGUAGE_REGISTRY.items()
    ]


@router.get("/providers/health")
def get_provider_health(db: Session = Depends(get_db)):
    settings = get_settings()
    rows = db.execute(
        select(SubmissionExecutionJob.status, func.count(SubmissionExecutionJob.id)).group_by(
            SubmissionExecutionJob.status
        )
    ).all()
    counts = {s.value if hasattr(s, "value") else str(s): count for s, count in rows}
    return {
        "active_provider": settings.SANDBOX_PROVIDER,
        "available_providers": ["local", "mock", "piston", "judge0"],
        "queue_counts": {
            "queued": counts.get("queued", 0),
            "running": counts.get("running", 0),
            "completed": counts.get("completed", 0),
            "failed": counts.get("failed", 0),
            "timed_out": counts.get("timed_out", 0),
        },
    }


@router.get("/jobs/my")
def list_my_execution_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(SubmissionExecutionJob, Submission)
        .join(Submission, SubmissionExecutionJob.submission_id == Submission.id)
        .where(Submission.user_id == current_user.id)
        .order_by(desc(SubmissionExecutionJob.created_at))
        .limit(30)
    ).all()
    return [
        {
            "id": job.id,
            "submission_id": job.submission_id,
            "challenge_id": sub.challenge_id,
            "provider": job.provider,
            "language": job.language,
            "status": job.status.value,
            "runtime_ms": job.runtime_ms,
            "memory_kb": job.memory_kb,
            "retry_count": job.retry_count,
            "score": sub.score,
            "diagnostics": job.diagnostics,
            "created_at": job.created_at.isoformat(),
        }
        for job, sub in rows
    ]


@router.post("/jobs/{job_id}/retry")
def retry_execution_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(SubmissionExecutionJob, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution job not found")
    sub = db.get(Submission, job.submission_id)
    if not sub or sub.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to retry this job")
    if job.status not in (ExecutionJobStatus.FAILED, ExecutionJobStatus.TIMED_OUT):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only failed or timed-out jobs can be retried",
        )
    if job.retry_count >= MAX_JOB_RETRIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum retry limit ({MAX_JOB_RETRIES}) reached",
        )

    challenge = db.get(Challenge, sub.challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    score, passed, details = evaluate_coding_submission(challenge.config, sub.payload)
    job.retry_count += 1
    job.status = ExecutionJobStatus.COMPLETED if passed else ExecutionJobStatus.FAILED
    job.diagnostics = details
    job.finished_at = datetime.now(UTC)

    sub.score = score
    sub.status = SubmissionStatus.GRADED if passed else SubmissionStatus.FAILED
    sub.feedback = "All test cases passed!" if passed else "Retry completed with failing test cases."

    db.add_all([job, sub])
    db.commit()
    db.refresh(job)
    return {
        "id": job.id,
        "status": job.status.value,
        "retry_count": job.retry_count,
        "score": sub.score,
        "passed": passed,
    }

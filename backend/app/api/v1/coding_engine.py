from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, ChallengeCategory, Submission, SubmissionStatus
from app.models.challenge_ext import ExecutionJobStatus, SubmissionExecutionJob
from app.models.user import User, UserRole
from app.services.coding_sandbox import LANGUAGE_REGISTRY, evaluate_coding_submission
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/coding", tags=["Coding Execution"])
MAX_JOB_RETRIES = 3


def classify_execution_failure(details: dict) -> str:
    """Classify sandbox execution diagnostics into a clear failure category."""
    if details.get("passed"):
        return "passed"
    if details.get("timed_out"):
        return "timeout"
    cases = details.get("cases") or []
    stderr_blob = " ".join(str(c.get("stderr") or "") for c in cases).lower()
    if "syntaxerror" in stderr_blob or "indentationerror" in stderr_blob or "compile" in stderr_blob:
        return "compilation_error"
    if stderr_blob.strip():
        return "runtime_error"
    return "wrong_answer"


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
            "failure_type": classify_execution_failure(
                {**(job.diagnostics or {}), "passed": sub.passed}
            ),
            "runtime_ms": job.runtime_ms,
            "memory_kb": job.memory_kb,
            "retry_count": job.retry_count,
            "score": sub.score,
            "diagnostics": job.diagnostics,
            "created_at": job.created_at.isoformat(),
        }
        for job, sub in rows
    ]


@router.get("/jobs/{job_id}")
def get_execution_job_detail(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.get(SubmissionExecutionJob, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution job not found")
    sub = db.get(Submission, job.submission_id)
    if not sub or (sub.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this job")
    return {
        "id": job.id,
        "submission_id": job.submission_id,
        "challenge_id": sub.challenge_id,
        "provider": job.provider,
        "language": job.language,
        "status": job.status.value,
        "failure_type": classify_execution_failure({**(job.diagnostics or {}), "passed": sub.passed}),
        "runtime_ms": job.runtime_ms,
        "memory_kb": job.memory_kb,
        "retry_count": job.retry_count,
        "score": sub.score,
        "passed": sub.passed,
        "diagnostics": job.diagnostics,
    }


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
    timed_out = bool(details.get("timed_out")) or any(
        bool(c.get("timed_out")) for c in (details.get("cases") or [])
    )
    failure_type = classify_execution_failure({**details, "passed": passed, "timed_out": timed_out})
    job.retry_count += 1
    if passed:
        job.status = ExecutionJobStatus.COMPLETED
    elif timed_out:
        job.status = ExecutionJobStatus.TIMED_OUT
    else:
        job.status = ExecutionJobStatus.FAILED
    job.diagnostics = {**details, "failure_type": failure_type}
    job.finished_at = datetime.now(UTC)

    sub.score = score
    sub.passed = passed
    sub.graded_at = datetime.now(UTC)
    sub.status = SubmissionStatus.GRADED if passed else SubmissionStatus.FAILED
    sub.feedback = (
        "All test cases passed!"
        if passed
        else f"Retry completed ({failure_type.replace('_', ' ')})."
    )

    if passed:
        award_xp(
            db,
            user_id=sub.user_id,
            amount=challenge.xp_reward,
            reason=f"challenge_pass:{challenge.id}",
            reference_key=f"challenge:{challenge.id}:u{sub.user_id}",
        )

    db.add_all([job, sub])
    db.commit()
    db.refresh(job)
    return {
        "id": job.id,
        "status": job.status.value,
        "failure_type": failure_type,
        "retry_count": job.retry_count,
        "score": sub.score,
        "passed": passed,
    }


@router.get("/submissions/{submission_id}/diagnostics")
def get_submission_diagnostics(
    submission_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Submission, submission_id)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    ch = db.get(Challenge, sub.challenge_id)
    if (
        sub.user_id != current_user.id
        and (not ch or ch.creator_id != current_user.id)
        and current_user.role != UserRole.ADMIN
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view diagnostics")
    job = db.scalar(select(SubmissionExecutionJob).where(SubmissionExecutionJob.submission_id == sub.id))
    raw_diag = dict(job.diagnostics or {}) if job else {}
    safe_cases = []
    for c in raw_diag.get("cases") or []:
        if isinstance(c, dict) and c.get("is_hidden"):
            safe_cases.append({"is_hidden": True, "passed": bool(c.get("passed"))})
        elif isinstance(c, dict):
            safe_cases.append(c)
    return {
        "submission_id": sub.id,
        "challenge_id": sub.challenge_id,
        "status": sub.status.value,
        "score": sub.score,
        "passed": sub.passed,
        "job": {
            "id": job.id,
            "provider": job.provider,
            "language": job.language,
            "status": job.status.value,
            "runtime_ms": job.runtime_ms,
            "memory_kb": job.memory_kb,
            "retry_count": job.retry_count,
            "failure_type": classify_execution_failure(raw_diag),
            "cases": safe_cases,
        }
        if job
        else None,
    }


@router.get("/my-stats")
def get_my_coding_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subs = list(
        db.scalars(
            select(Submission).where(
                Submission.user_id == current_user.id,
                Submission.category == ChallengeCategory.CODING,
            )
        ).all()
    )
    if not subs:
        return {
            "total_submissions": 0,
            "passed_submissions": 0,
            "pass_rate": 0.0,
            "average_runtime_ms": 0.0,
            "by_language": {},
        }
    sub_ids = [s.id for s in subs]
    jobs = list(
        db.scalars(
            select(SubmissionExecutionJob).where(SubmissionExecutionJob.submission_id.in_(sub_ids))
        ).all()
    )
    runtimes = [float(j.runtime_ms) for j in jobs if j.runtime_ms is not None]
    by_lang: dict[str, int] = {}
    for j in jobs:
        by_lang[j.language] = by_lang.get(j.language, 0) + 1
    passed = sum(1 for s in subs if s.passed)
    return {
        "total_submissions": len(subs),
        "passed_submissions": passed,
        "pass_rate": round((passed / len(subs)) * 100.0, 2),
        "average_runtime_ms": round(sum(runtimes) / len(runtimes), 2) if runtimes else 0.0,
        "by_language": by_lang,
    }


@router.get("/my-submissions")
def list_my_coding_submissions(
    language: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Submission, Challenge.title, SubmissionExecutionJob)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .outerjoin(SubmissionExecutionJob, SubmissionExecutionJob.submission_id == Submission.id)
        .where(
            Submission.user_id == current_user.id,
            Submission.category == ChallengeCategory.CODING,
        )
        .order_by(desc(Submission.submitted_at))
        .limit(limit)
    ).all()
    result = []
    for sub, ch_title, job in rows:
        job_lang = job.language if job else None
        if language and (job_lang or "").lower() != language.strip().lower():
            continue
        result.append(
            {
                "submission_id": sub.id,
                "challenge_id": sub.challenge_id,
                "challenge_title": ch_title,
                "score": sub.score,
                "passed": sub.passed,
                "status": sub.status.value,
                "language": job_lang,
                "runtime_ms": job.runtime_ms if job else None,
                "submitted_at": sub.submitted_at.isoformat(),
            }
        )
    return result

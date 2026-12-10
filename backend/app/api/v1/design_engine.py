from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, ChallengeCategory, Submission
from app.models.design_review import DesignReview
from app.models.design_v2 import (
    DesignEvaluatorAssignment,
    DesignRevisionRequest,
    DesignSubmissionAsset,
)
from app.models.notification import NotificationCategory
from app.models.user import User, UserRole
from app.services.notification_service import create_notification

router = APIRouter(prefix="/designs", tags=["Design Assessment"])

ALLOWED_DESIGN_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/svg+xml",
    "application/pdf",
}
MAX_DESIGN_FILE_BYTES = 15 * 1024 * 1024


class DesignAssetCreateRequest(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=64)
    file_size_bytes: int = Field(ge=1, le=MAX_DESIGN_FILE_BYTES)
    asset_url: str = Field(min_length=5, max_length=500)
    notes: str = ""


class AssignEvaluatorRequest(BaseModel):
    evaluator_id: int


class RevisionRequestBody(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)
    checklist: list[str] = Field(default_factory=list)


def _assert_reviewer_access(submission: Submission, user: User, db: Session) -> None:
    if user.role in (UserRole.ADMIN, UserRole.REVIEWER, UserRole.ORG_ADMIN):
        return
    challenge = db.get(Challenge, submission.challenge_id)
    if challenge and challenge.creator_id == user.id:
        return
    assigned = db.scalar(
        select(DesignEvaluatorAssignment).where(
            DesignEvaluatorAssignment.submission_id == submission.id,
            DesignEvaluatorAssignment.evaluator_id == user.id,
        )
    )
    if not assigned:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reviewer access required")


@router.post("/submissions/{submission_id}/assets", status_code=status.HTTP_201_CREATED)
def upload_design_asset(
    submission_id: int,
    payload: DesignAssetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    if sub.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only submission owner can add assets")

    mime = payload.mime_type.strip().lower()
    if mime not in ALLOWED_DESIGN_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{mime}'. Allowed: PNG, JPEG, WEBP, SVG, PDF.",
        )

    max_ver = (
        db.scalar(
            select(func.max(DesignSubmissionAsset.version_number)).where(
                DesignSubmissionAsset.submission_id == submission_id
            )
        )
        or 0
    )
    asset = DesignSubmissionAsset(
        submission_id=submission_id,
        version_number=max_ver + 1,
        file_name=payload.file_name.strip(),
        mime_type=mime,
        file_size_bytes=payload.file_size_bytes,
        asset_url=payload.asset_url.strip(),
        notes=payload.notes.strip(),
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {
        "id": asset.id,
        "submission_id": asset.submission_id,
        "version_number": asset.version_number,
        "file_name": asset.file_name,
        "mime_type": asset.mime_type,
        "file_size_bytes": asset.file_size_bytes,
        "asset_url": asset.asset_url,
    }


@router.get("/submissions/{submission_id}/assets")
def list_design_assets(submission_id: int, db: Session = Depends(get_db)):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    rows = db.scalars(
        select(DesignSubmissionAsset)
        .where(DesignSubmissionAsset.submission_id == submission_id)
        .order_by(desc(DesignSubmissionAsset.version_number))
    ).all()
    return [
        {
            "id": a.id,
            "version_number": a.version_number,
            "file_name": a.file_name,
            "mime_type": a.mime_type,
            "file_size_bytes": a.file_size_bytes,
            "asset_url": a.asset_url,
            "notes": a.notes,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/submissions/{submission_id}/assign", status_code=status.HTTP_201_CREATED)
def assign_evaluator(
    submission_id: int,
    payload: AssignEvaluatorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    _assert_reviewer_access(sub, current_user, db)

    evaluator = db.get(User, payload.evaluator_id)
    if not evaluator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evaluator user not found")

    existing = db.scalar(
        select(DesignEvaluatorAssignment).where(
            DesignEvaluatorAssignment.submission_id == submission_id,
            DesignEvaluatorAssignment.evaluator_id == payload.evaluator_id,
        )
    )
    if existing:
        return {"id": existing.id, "status": existing.status, "evaluator_id": existing.evaluator_id}

    assignment = DesignEvaluatorAssignment(
        submission_id=submission_id,
        evaluator_id=payload.evaluator_id,
        assigned_by=current_user.id,
        status="assigned",
    )
    db.add(assignment)
    create_notification(
        db,
        user_id=payload.evaluator_id,
        title="New Design Review Assigned",
        message=f"You have been assigned to review design submission #{submission_id}.",
        category=NotificationCategory.REVIEW_RECEIVED,
    )
    db.commit()
    db.refresh(assignment)
    return {"id": assignment.id, "status": assignment.status, "evaluator_id": assignment.evaluator_id}


@router.get("/assignments/my")
def list_my_assignments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DesignEvaluatorAssignment, Submission, Challenge.title)
        .join(Submission, Submission.id == DesignEvaluatorAssignment.submission_id)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(DesignEvaluatorAssignment.evaluator_id == current_user.id)
        .order_by(desc(DesignEvaluatorAssignment.created_at))
    ).all()
    return [
        {
            "assignment_id": a.id,
            "submission_id": sub.id,
            "challenge_id": sub.challenge_id,
            "challenge_title": ch_title,
            "status": a.status,
            "created_at": a.created_at.isoformat(),
        }
        for a, sub, ch_title in rows
    ]


@router.post("/submissions/{submission_id}/revision-request", status_code=status.HTTP_201_CREATED)
def request_design_revision(
    submission_id: int,
    payload: RevisionRequestBody,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    _assert_reviewer_access(sub, current_user, db)

    rev = DesignRevisionRequest(
        submission_id=submission_id,
        reviewer_id=current_user.id,
        reason=payload.reason.strip(),
        checklist=payload.checklist,
    )
    db.add(rev)

    assignment = db.scalar(
        select(DesignEvaluatorAssignment).where(
            DesignEvaluatorAssignment.submission_id == submission_id,
            DesignEvaluatorAssignment.evaluator_id == current_user.id,
        )
    )
    if assignment:
        assignment.status = "revision_requested"
        db.add(assignment)

    create_notification(
        db,
        user_id=sub.user_id,
        title="Design Revision Requested",
        message=f"Reviewer requested updates on submission #{submission_id}: {payload.reason[:120]}",
        category=NotificationCategory.REVIEW_RECEIVED,
    )
    db.commit()
    db.refresh(rev)
    return {
        "id": rev.id,
        "submission_id": rev.submission_id,
        "reason": rev.reason,
        "checklist": rev.checklist,
        "resolved": rev.resolved,
    }


@router.get("/submissions/{submission_id}/reviews")
def get_design_review_history(submission_id: int, db: Session = Depends(get_db)):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")

    reviews = db.scalars(
        select(DesignReview).where(DesignReview.submission_id == submission_id).order_by(desc(DesignReview.created_at))
    ).all()
    revisions = db.scalars(
        select(DesignRevisionRequest)
        .where(DesignRevisionRequest.submission_id == submission_id)
        .order_by(desc(DesignRevisionRequest.created_at))
    ).all()
    return {
        "submission_id": submission_id,
        "reviews": [
            {
                "id": r.id,
                "reviewer_id": r.reviewer_id,
                "rubric_scores": r.rubric_scores,
                "total_score": r.total_score,
                "comments": r.comments,
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ],
        "revision_requests": [
            {
                "id": rv.id,
                "reviewer_id": rv.reviewer_id,
                "reason": rv.reason,
                "checklist": rv.checklist,
                "resolved": rv.resolved,
                "created_at": rv.created_at.isoformat(),
            }
            for rv in revisions
        ],
    }


@router.get("/submissions/{submission_id}/versions")
def get_design_submission_versions(submission_id: int, db: Session = Depends(get_db)):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    assets = list(
        db.scalars(
            select(DesignSubmissionAsset)
            .where(DesignSubmissionAsset.submission_id == submission_id)
            .order_by(DesignSubmissionAsset.version_number.asc())
        ).all()
    )
    return {
        "submission_id": submission_id,
        "version_count": len(assets),
        "latest_version": assets[-1].version_number if assets else 0,
        "assets": [
            {
                "id": a.id,
                "version_number": a.version_number,
                "file_name": a.file_name,
                "mime_type": a.mime_type,
                "file_size_bytes": a.file_size_bytes,
                "asset_url": a.asset_url,
                "notes": a.notes,
                "created_at": a.created_at.isoformat(),
            }
            for a in assets
        ],
    }


@router.post("/submissions/{submission_id}/revision-request/{revision_id}/resolve")
def resolve_design_revision(
    submission_id: int,
    revision_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    if sub.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only submission owner can resolve revisions")
    rev = db.scalar(
        select(DesignRevisionRequest).where(
            DesignRevisionRequest.id == revision_id,
            DesignRevisionRequest.submission_id == submission_id,
        )
    )
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Revision request not found")
    rev.resolved = True
    db.add(rev)
    db.commit()
    db.refresh(rev)
    return {"id": rev.id, "submission_id": rev.submission_id, "resolved": rev.resolved}


@router.get("/submissions/{submission_id}/rubric-summary")
def get_design_rubric_summary(submission_id: int, db: Session = Depends(get_db)):
    sub = db.get(Submission, submission_id)
    if not sub or sub.category != ChallengeCategory.DESIGN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design submission not found")
    reviews = list(
        db.scalars(select(DesignReview).where(DesignReview.submission_id == submission_id)).all()
    )
    if not reviews:
        return {
            "submission_id": submission_id,
            "review_count": 0,
            "average_total_score": 0.0,
            "criteria_averages": {},
        }
    totals = [float(r.total_score) for r in reviews]
    criteria_buckets: dict[str, list[float]] = {}
    for r in reviews:
        for k, v in (r.rubric_scores or {}).items():
            if isinstance(v, (int, float)):
                criteria_buckets.setdefault(k, []).append(float(v))
    return {
        "submission_id": submission_id,
        "review_count": len(reviews),
        "average_total_score": round(sum(totals) / len(totals), 2),
        "criteria_averages": {
            k: round(sum(vals) / len(vals), 2) for k, vals in criteria_buckets.items()
        },
    }


@router.get("/submissions/my")
def list_my_design_submissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Submission, Challenge.title)
        .join(Challenge, Challenge.id == Submission.challenge_id)
        .where(
            Submission.user_id == current_user.id,
            Submission.category == ChallengeCategory.DESIGN,
        )
        .order_by(desc(Submission.submitted_at))
    ).all()
    if not rows:
        return []
    sub_ids = [s.id for s, _ in rows]
    asset_counts = dict(
        db.execute(
            select(DesignSubmissionAsset.submission_id, func.count(DesignSubmissionAsset.id))
            .where(DesignSubmissionAsset.submission_id.in_(sub_ids))
            .group_by(DesignSubmissionAsset.submission_id)
        ).all()
    )
    open_rev_counts = dict(
        db.execute(
            select(DesignRevisionRequest.submission_id, func.count(DesignRevisionRequest.id))
            .where(
                DesignRevisionRequest.submission_id.in_(sub_ids),
                DesignRevisionRequest.resolved.is_(False),
            )
            .group_by(DesignRevisionRequest.submission_id)
        ).all()
    )
    return [
        {
            "submission_id": s.id,
            "challenge_id": s.challenge_id,
            "challenge_title": ch_title,
            "status": s.status.value,
            "score": s.score,
            "assets_count": int(asset_counts.get(s.id, 0)),
            "open_revisions_count": int(open_rev_counts.get(s.id, 0)),
            "submitted_at": s.submitted_at.isoformat(),
        }
        for s, ch_title in rows
    ]


@router.get("/submissions/my/summary")
def get_my_design_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subs = list(
        db.scalars(
            select(Submission).where(
                Submission.user_id == current_user.id,
                Submission.category == ChallengeCategory.DESIGN,
            )
        ).all()
    )
    if not subs:
        return {
            "total_submissions": 0,
            "reviewed_count": 0,
            "pending_count": 0,
            "average_score": 0.0,
            "open_revisions_count": 0,
        }
    sub_ids = [s.id for s in subs]
    reviewed = [s for s in subs if s.status.value in ("reviewed", "graded")]
    open_revs = int(
        db.scalar(
            select(func.count(DesignRevisionRequest.id)).where(
                DesignRevisionRequest.submission_id.in_(sub_ids),
                DesignRevisionRequest.resolved.is_(False),
            )
        )
        or 0
    )
    avg_score = round(sum(s.score for s in reviewed) / len(reviewed), 2) if reviewed else 0.0
    return {
        "total_submissions": len(subs),
        "reviewed_count": len(reviewed),
        "pending_count": len(subs) - len(reviewed),
        "average_score": avg_score,
        "open_revisions_count": open_revs,
    }

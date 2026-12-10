from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge
from app.models.challenge_ext import ChallengeBookmark, ChallengeComment, SubmissionExecutionJob
from app.models.user import User, UserRole
from app.services.assessment_analytics import compute_challenge_analytics
from app.services.code_quality import analyze_python_code

router = APIRouter(prefix="/challenges", tags=["Challenge Extensions"])


class CommentCreate(BaseModel):
    body: str = Field(min_length=2, max_length=2000)
    parent_id: int | None = None


class CommentUpdate(BaseModel):
    body: str = Field(min_length=2, max_length=2000)


class CommentOut(BaseModel):
    id: int
    challenge_id: int
    user_id: int
    parent_id: int | None
    body: str
    upvotes: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CodeQualityRequest(BaseModel):
    code: str


class ExecutionJobOut(BaseModel):
    id: int
    submission_id: int
    provider: str
    language: str
    status: str
    runtime_ms: int
    memory_kb: int
    retry_count: int
    diagnostics: dict
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/bookmarks/my")
def list_my_bookmarks(
    category: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Challenge)
        .join(ChallengeBookmark, ChallengeBookmark.challenge_id == Challenge.id)
        .where(ChallengeBookmark.user_id == current_user.id)
    )
    if category:
        stmt = stmt.where(Challenge.category == category)
    return list(db.scalars(stmt.order_by(ChallengeBookmark.created_at.desc())).all())


@router.post("/{challenge_id}/bookmark")
def toggle_bookmark(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    existing = db.scalar(
        select(ChallengeBookmark).where(
            ChallengeBookmark.challenge_id == challenge_id,
            ChallengeBookmark.user_id == current_user.id,
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"bookmarked": False}
    db.add(ChallengeBookmark(challenge_id=challenge_id, user_id=current_user.id))
    db.commit()
    return {"bookmarked": True}


@router.get("/{challenge_id}/comments", response_model=list[CommentOut])
def list_comments(challenge_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(ChallengeComment)
        .where(ChallengeComment.challenge_id == challenge_id)
        .order_by(ChallengeComment.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/{challenge_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    challenge_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if payload.parent_id is not None:
        parent = db.scalar(
            select(ChallengeComment).where(
                ChallengeComment.id == payload.parent_id,
                ChallengeComment.challenge_id == challenge_id,
            )
        )
        if not parent:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent comment not found in challenge")
    comment = ChallengeComment(
        challenge_id=challenge_id,
        user_id=current_user.id,
        parent_id=payload.parent_id,
        body=payload.body,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.patch("/comments/{comment_id}", response_model=CommentOut)
def update_comment(
    comment_id: int,
    payload: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = db.get(ChallengeComment, comment_id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not comment author")
    comment.body = payload.body
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = db.get(ChallengeComment, comment_id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not comment author")
    db.delete(comment)
    db.commit()


@router.post("/comments/{comment_id}/upvote", response_model=CommentOut)
def upvote_comment(
    comment_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = db.get(ChallengeComment, comment_id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    comment.upvotes += 1
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/{challenge_id}/analytics")
def get_challenge_analytics(challenge_id: int, db: Session = Depends(get_db)):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return compute_challenge_analytics(db, challenge_id)


@router.post("/code-quality")
def check_code_quality(payload: CodeQualityRequest, _: User = Depends(get_current_user)):
    return analyze_python_code(payload.code)


@router.get("/submissions/{submission_id}/execution-job", response_model=ExecutionJobOut)
def get_execution_job(
    submission_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.scalar(select(SubmissionExecutionJob).where(SubmissionExecutionJob.submission_id == submission_id))
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution job not found")
    return job

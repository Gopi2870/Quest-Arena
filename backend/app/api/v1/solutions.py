from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, Submission
from app.models.solution import SharedSolution
from app.models.solution_votes_pr32 import SolutionVote
from app.models.user import User, UserRole

router = APIRouter(prefix="/solutions", tags=["Peer Solutions & Editorials"])


class SolutionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    language: str = "python"
    code_or_notes: str = Field(min_length=5)
    complexity_notes: str = ""


class SolutionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    code_or_notes: str | None = Field(default=None, min_length=5)
    complexity_notes: str | None = None


class SolutionOut(BaseModel):
    id: int
    challenge_id: int
    author_id: int
    title: str
    language: str
    code_or_notes: str
    complexity_notes: str
    upvotes: int
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/challenge/{challenge_id}", response_model=list[SolutionOut])
def list_challenge_solutions(
    challenge_id: int,
    language: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(SharedSolution).where(SharedSolution.challenge_id == challenge_id)
    if language:
        stmt = stmt.where(SharedSolution.language == language.strip().lower())
    stmt = stmt.order_by(SharedSolution.upvotes.desc(), SharedSolution.created_at.desc())
    return list(db.scalars(stmt).all())


@router.get("/my", response_model=list[SolutionOut])
def list_my_solutions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(SharedSolution)
            .where(SharedSolution.author_id == current_user.id)
            .order_by(SharedSolution.created_at.desc())
        ).all()
    )


@router.get("/my/stats")
def get_my_solution_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_published = int(
        db.scalar(select(func.count(SharedSolution.id)).where(SharedSolution.author_id == current_user.id)) or 0
    )
    total_upvotes = int(
        db.scalar(
            select(func.coalesce(func.sum(SharedSolution.upvotes), 0)).where(
                SharedSolution.author_id == current_user.id
            )
        )
        or 0
    )
    langs = list(
        db.scalars(
            select(SharedSolution.language)
            .where(SharedSolution.author_id == current_user.id)
            .distinct()
        ).all()
    )
    return {
        "total_published": total_published,
        "total_upvotes_received": total_upvotes,
        "languages_used": sorted(langs),
    }


@router.get("/top", response_model=list[SolutionOut])
def list_top_solutions(
    language: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(SharedSolution)
    if language:
        stmt = stmt.where(SharedSolution.language == language.strip().lower())
    return list(
        db.scalars(stmt.order_by(SharedSolution.upvotes.desc(), SharedSolution.id.desc()).limit(limit)).all()
    )


@router.post("/challenge/{challenge_id}", response_model=SolutionOut, status_code=status.HTTP_201_CREATED)
def publish_solution(
    challenge_id: int,
    payload: SolutionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ch = db.get(Challenge, challenge_id)
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    passed = db.scalar(
        select(Submission).where(
            Submission.challenge_id == challenge_id,
            Submission.user_id == current_user.id,
            Submission.passed.is_(True),
        )
    )
    if not passed and ch.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pass this challenge before publishing an editorial solution",
        )

    sol = SharedSolution(
        challenge_id=challenge_id,
        author_id=current_user.id,
        title=payload.title,
        language=payload.language,
        code_or_notes=payload.code_or_notes,
        complexity_notes=payload.complexity_notes,
    )
    db.add(sol)
    db.commit()
    db.refresh(sol)
    return sol


@router.post("/{solution_id}/upvote", response_model=SolutionOut)
def upvote_solution(
    solution_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sol = db.get(SharedSolution, solution_id)
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solution not found")
    existing = db.scalar(
        select(SolutionVote).where(
            SolutionVote.solution_id == solution_id,
            SolutionVote.user_id == current_user.id,
        )
    )
    if not existing:
        db.add(SolutionVote(solution_id=solution_id, user_id=current_user.id))
        sol.upvotes += 1
        db.add(sol)
        db.commit()
        db.refresh(sol)
    return sol


@router.delete("/{solution_id}/upvote", response_model=SolutionOut)
def remove_upvote(
    solution_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sol = db.get(SharedSolution, solution_id)
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solution not found")
    existing = db.scalar(
        select(SolutionVote).where(
            SolutionVote.solution_id == solution_id,
            SolutionVote.user_id == current_user.id,
        )
    )
    if existing:
        db.delete(existing)
        sol.upvotes = max(0, sol.upvotes - 1)
        db.add(sol)
        db.commit()
        db.refresh(sol)
    return sol


@router.patch("/{solution_id}", response_model=SolutionOut)
def update_solution(
    solution_id: int,
    payload: SolutionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sol = db.get(SharedSolution, solution_id)
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solution not found")
    if sol.author_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not solution author")
    if payload.title is not None:
        sol.title = payload.title
    if payload.code_or_notes is not None:
        sol.code_or_notes = payload.code_or_notes
    if payload.complexity_notes is not None:
        sol.complexity_notes = payload.complexity_notes
    db.add(sol)
    db.commit()
    db.refresh(sol)
    return sol


@router.delete("/{solution_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_solution(
    solution_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sol = db.get(SharedSolution, solution_id)
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solution not found")
    if sol.author_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not solution author")
    db.delete(sol)
    db.commit()

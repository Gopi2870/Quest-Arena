from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import Challenge, Submission
from app.models.solution import SharedSolution
from app.models.user import User

router = APIRouter(prefix="/solutions", tags=["Peer Solutions & Editorials"])


class SolutionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    language: str = "python"
    code_or_notes: str = Field(min_length=5)
    complexity_notes: str = ""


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
def list_challenge_solutions(challenge_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(SharedSolution)
        .where(SharedSolution.challenge_id == challenge_id)
        .order_by(SharedSolution.upvotes.desc(), SharedSolution.created_at.desc())
    )
    return list(db.scalars(stmt).all())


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
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sol = db.get(SharedSolution, solution_id)
    if not sol:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solution not found")
    sol.upvotes += 1
    db.add(sol)
    db.commit()
    db.refresh(sol)
    return sol

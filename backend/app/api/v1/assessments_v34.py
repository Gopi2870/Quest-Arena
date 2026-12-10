from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.assessment_v34 import AssessmentScheduleWindow, DesignRubricTemplate
from app.models.challenge import Challenge
from app.models.user import User, UserRole

router = APIRouter(prefix="/assessments/v3", tags=["Assessments Rubrics & Scheduling"])


class RubricCriterion(BaseModel):
    key: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=2, max_length=120)
    max_score: int = Field(default=10, ge=1, le=100)
    weight: float = Field(default=1.0, gt=0.0, le=10.0)


class RubricCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=500)
    criteria: list[RubricCriterion] = Field(min_length=1, max_length=20)
    is_default: bool = False


class ScheduleWindowRequest(BaseModel):
    opens_at: datetime
    closes_at: datetime
    max_duration_minutes: int = Field(default=60, ge=5, le=480)
    allow_late_submission: bool = False


@router.post("/rubrics", status_code=status.HTTP_201_CREATED)
def create_rubric_template(
    payload: RubricCreateRequest,
    creator: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    tpl = DesignRubricTemplate(
        name=payload.name,
        description=payload.description,
        criteria=[c.model_dump() for c in payload.criteria],
        is_default=payload.is_default,
        created_by_id=creator.id,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return {
        "id": tpl.id,
        "name": tpl.name,
        "criteria": tpl.criteria,
        "is_default": tpl.is_default,
    }


@router.get("/rubrics")
def list_rubric_templates(db: Session = Depends(get_db)):
    rows = db.scalars(select(DesignRubricTemplate).order_by(DesignRubricTemplate.id.desc())).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "criteria": r.criteria,
            "is_default": r.is_default,
        }
        for r in rows
    ]


@router.put("/challenges/{challenge_id}/schedule")
def set_challenge_schedule_window(
    challenge_id: int,
    payload: ScheduleWindowRequest,
    organizer: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN)),
    db: Session = Depends(get_db),
):
    ch = db.get(Challenge, challenge_id)
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if payload.opens_at >= payload.closes_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="opens_at must precede closes_at")

    win = db.scalar(
        select(AssessmentScheduleWindow).where(AssessmentScheduleWindow.challenge_id == challenge_id)
    )
    if not win:
        win = AssessmentScheduleWindow(
            challenge_id=challenge_id,
            opens_at=payload.opens_at,
            closes_at=payload.closes_at,
            max_duration_minutes=payload.max_duration_minutes,
            allow_late_submission=payload.allow_late_submission,
            created_by_id=organizer.id,
        )
        db.add(win)
    else:
        win.opens_at = payload.opens_at
        win.closes_at = payload.closes_at
        win.max_duration_minutes = payload.max_duration_minutes
        win.allow_late_submission = payload.allow_late_submission
        win.updated_at = datetime.now(UTC)

    db.commit()
    db.refresh(win)
    return {
        "challenge_id": win.challenge_id,
        "opens_at": win.opens_at.isoformat(),
        "closes_at": win.closes_at.isoformat(),
        "max_duration_minutes": win.max_duration_minutes,
        "allow_late_submission": win.allow_late_submission,
    }


@router.get("/challenges/{challenge_id}/schedule")
def get_challenge_schedule_window(challenge_id: int, db: Session = Depends(get_db)):
    win = db.scalar(
        select(AssessmentScheduleWindow).where(AssessmentScheduleWindow.challenge_id == challenge_id)
    )
    if not win:
        return {"challenge_id": challenge_id, "scheduled": False, "is_open": True}

    now = datetime.now(UTC)
    opens = win.opens_at if win.opens_at.tzinfo else win.opens_at.replace(tzinfo=UTC)
    closes = win.closes_at if win.closes_at.tzinfo else win.closes_at.replace(tzinfo=UTC)
    is_open = opens <= now <= closes
    return {
        "challenge_id": challenge_id,
        "scheduled": True,
        "opens_at": opens.isoformat(),
        "closes_at": closes.isoformat(),
        "max_duration_minutes": win.max_duration_minutes,
        "allow_late_submission": win.allow_late_submission,
        "is_open": is_open,
    }

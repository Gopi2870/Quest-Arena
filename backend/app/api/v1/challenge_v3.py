import csv
import io
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    Submission,
)
from app.models.challenge_v3 import ChallengePrerequisite, ChallengeTemplate, ChallengeVersion
from app.models.user import User, UserRole

router = APIRouter(prefix="/challenges", tags=["Challenges"])


class TemplateCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    category: ChallengeCategory
    difficulty: ChallengeDifficulty = ChallengeDifficulty.MEDIUM
    description: str = ""
    default_rules: str = ""
    default_config: dict = Field(default_factory=dict)
    max_xp: int = Field(default=150, ge=10, le=5000)
    is_public: bool = True


class TemplateOut(BaseModel):
    id: int
    name: str
    category: ChallengeCategory
    difficulty: ChallengeDifficulty
    description: str
    default_rules: str
    default_config: dict
    max_xp: int
    is_public: bool
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class InstantiateTemplateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    publish: bool = False
    max_xp: int | None = Field(default=None, ge=10, le=5000)


class VersionCreateRequest(BaseModel):
    change_summary: str = Field(min_length=3, max_length=255)


class PrerequisiteCreateRequest(BaseModel):
    prerequisite_challenge_id: int
    min_score: int = Field(default=50, ge=0, le=100)


def _assert_challenge_editor(challenge: Challenge, user: User) -> None:
    if challenge.creator_id != user.id and user.role not in (UserRole.ADMIN, UserRole.ORG_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify this challenge")


@router.get("/templates", response_model=list[TemplateOut])
def list_challenge_templates(
    category: ChallengeCategory | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(ChallengeTemplate).where(
        or_(ChallengeTemplate.is_public.is_(True), ChallengeTemplate.created_by == current_user.id)
    )
    if category is not None:
        stmt = stmt.where(ChallengeTemplate.category == category)
    return list(db.scalars(stmt.order_by(desc(ChallengeTemplate.created_at))).all())


@router.post("/templates", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
def create_challenge_template(
    payload: TemplateCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tpl = ChallengeTemplate(
        name=payload.name,
        category=payload.category,
        difficulty=payload.difficulty,
        description=payload.description,
        default_rules=payload.default_rules,
        default_config=payload.default_config,
        max_xp=payload.max_xp,
        is_public=payload.is_public,
        created_by=current_user.id,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.post("/templates/{template_id}/instantiate", status_code=status.HTTP_201_CREATED)
def instantiate_from_template(
    template_id: int,
    payload: InstantiateTemplateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tpl = db.get(ChallengeTemplate, template_id)
    if not tpl or (not tpl.is_public and tpl.created_by != current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge template not found")

    slug_base = "-".join(payload.title.lower().split())[:60]
    cfg = dict(tpl.default_config)
    if tpl.default_rules:
        cfg.setdefault("rules", tpl.default_rules)
    challenge = Challenge(
        title=payload.title,
        slug=f"{slug_base}-{uuid.uuid4().hex[:6]}",
        description=tpl.description,
        category=tpl.category,
        difficulty=tpl.difficulty,
        status=ChallengeStatus.PUBLISHED if payload.publish else ChallengeStatus.DRAFT,
        config=cfg,
        xp_reward=payload.max_xp if payload.max_xp is not None else tpl.max_xp,
        creator_id=current_user.id,
    )
    db.add(challenge)
    db.flush()

    v1 = ChallengeVersion(
        challenge_id=challenge.id,
        version_number=1,
        title=challenge.title,
        description=challenge.description,
        rules=str(challenge.config.get("rules", "")),
        config=dict(challenge.config),
        change_summary=f"Created from template #{tpl.id} ({tpl.name})",
        created_by=current_user.id,
    )
    db.add(v1)
    db.commit()
    db.refresh(challenge)
    return {
        "id": challenge.id,
        "title": challenge.title,
        "slug": challenge.slug,
        "category": challenge.category.value,
        "status": challenge.status.value,
        "version_number": 1,
    }


@router.get("/{challenge_id}/versions")
def list_challenge_versions(challenge_id: int, db: Session = Depends(get_db)):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    rows = db.scalars(
        select(ChallengeVersion)
        .where(ChallengeVersion.challenge_id == challenge_id)
        .order_by(desc(ChallengeVersion.version_number))
    ).all()
    return [
        {
            "id": r.id,
            "challenge_id": r.challenge_id,
            "version_number": r.version_number,
            "title": r.title,
            "change_summary": r.change_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/{challenge_id}/versions", status_code=status.HTTP_201_CREATED)
def create_challenge_version(
    challenge_id: int,
    payload: VersionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    _assert_challenge_editor(challenge, current_user)

    max_ver = db.scalar(
        select(func.max(ChallengeVersion.version_number)).where(ChallengeVersion.challenge_id == challenge_id)
    ) or 0
    next_ver = max_ver + 1
    snap = ChallengeVersion(
        challenge_id=challenge.id,
        version_number=next_ver,
        title=challenge.title,
        description=challenge.description,
        rules=str(challenge.config.get("rules", "")),
        config=dict(challenge.config),
        change_summary=payload.change_summary,
        created_by=current_user.id,
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return {
        "id": snap.id,
        "challenge_id": snap.challenge_id,
        "version_number": snap.version_number,
        "change_summary": snap.change_summary,
    }


@router.get("/{challenge_id}/prerequisites")
def list_prerequisites(challenge_id: int, db: Session = Depends(get_db)):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    rows = db.scalars(
        select(ChallengePrerequisite).where(ChallengePrerequisite.challenge_id == challenge_id)
    ).all()
    return [
        {
            "id": r.id,
            "challenge_id": r.challenge_id,
            "prerequisite_challenge_id": r.prerequisite_challenge_id,
            "min_score": r.min_score,
        }
        for r in rows
    ]


@router.post("/{challenge_id}/prerequisites", status_code=status.HTTP_201_CREATED)
def add_prerequisite(
    challenge_id: int,
    payload: PrerequisiteCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    _assert_challenge_editor(challenge, current_user)

    if payload.prerequisite_challenge_id == challenge_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Challenge cannot depend on itself")
    if not db.get(Challenge, payload.prerequisite_challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prerequisite challenge not found")

    existing = db.scalar(
        select(ChallengePrerequisite).where(
            ChallengePrerequisite.challenge_id == challenge_id,
            ChallengePrerequisite.prerequisite_challenge_id == payload.prerequisite_challenge_id,
        )
    )
    if existing:
        existing.min_score = payload.min_score
        db.add(existing)
        db.commit()
        return {"id": existing.id, "min_score": existing.min_score}

    prereq = ChallengePrerequisite(
        challenge_id=challenge_id,
        prerequisite_challenge_id=payload.prerequisite_challenge_id,
        min_score=payload.min_score,
    )
    db.add(prereq)
    db.commit()
    db.refresh(prereq)
    return {"id": prereq.id, "prerequisite_challenge_id": prereq.prerequisite_challenge_id, "min_score": prereq.min_score}


@router.get("/{challenge_id}/prerequisites/check")
def check_prerequisites(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not db.get(Challenge, challenge_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    prereqs = db.scalars(
        select(ChallengePrerequisite).where(ChallengePrerequisite.challenge_id == challenge_id)
    ).all()

    unmet = []
    for p in prereqs:
        best_score = (
            db.scalar(
                select(func.max(Submission.score)).where(
                    Submission.challenge_id == p.prerequisite_challenge_id,
                    Submission.user_id == current_user.id,
                )
            )
            or 0
        )
        if best_score < p.min_score:
            unmet.append(
                {
                    "prerequisite_challenge_id": p.prerequisite_challenge_id,
                    "required_score": p.min_score,
                    "user_best_score": best_score,
                }
            )
    return {"eligible": len(unmet) == 0, "unmet_prerequisites": unmet}


@router.get("/{challenge_id}/leaderboard")
def get_challenge_leaderboard(
    challenge_id: int,
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    rows = db.execute(
        select(
            User.id.label("user_id"),
            User.username,
            func.max(Submission.score).label("best_score"),
            func.count(Submission.id).label("attempts"),
            func.min(Submission.id).label("first_submission_id"),
        )
        .join(Submission, Submission.user_id == User.id)
        .where(Submission.challenge_id == challenge_id)
        .group_by(User.id, User.username)
        .order_by(desc("best_score"), "first_submission_id")
        .limit(limit)
    ).all()
    return [
        {
            "rank": idx,
            "user_id": r.user_id,
            "username": r.username,
            "best_score": float(r.best_score or 0.0),
            "attempts": int(r.attempts),
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/{challenge_id}/participants/export")
def export_challenge_participants_csv(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    if challenge.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to export participants")

    participations = db.execute(
        select(ChallengeParticipation, User.username, User.email)
        .join(User, User.id == ChallengeParticipation.user_id)
        .where(ChallengeParticipation.challenge_id == challenge_id)
        .order_by(ChallengeParticipation.registered_at.asc())
    ).all()

    scores = dict(
        db.execute(
            select(Submission.user_id, func.max(Submission.score))
            .where(Submission.challenge_id == challenge_id)
            .group_by(Submission.user_id)
        ).all()
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["user_id", "username", "email", "participation_status", "best_score", "registered_at"])
    for p, username, email in participations:
        writer.writerow([
            p.user_id,
            username,
            email,
            p.status.value,
            float(scores.get(p.user_id, 0.0) or 0.0),
            p.registered_at.isoformat(),
        ])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="challenge_{challenge_id}_participants.csv"'},
    )

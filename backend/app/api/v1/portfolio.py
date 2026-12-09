import hashlib
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.certificate import Certificate
from app.models.challenge import Challenge, Submission
from app.models.gamification import Badge, UserBadge
from app.models.user import User

router = APIRouter(prefix="/portfolio", tags=["Portfolio & Certificates"])


class CertificateOut(BaseModel):
    id: int
    user_id: int
    challenge_id: int
    title: str
    verification_code: str
    issued_at: datetime

    model_config = {"from_attributes": True}


@router.post("/certificates/issue/{challenge_id}", response_model=CertificateOut, status_code=status.HTTP_201_CREATED)
def issue_certificate(
    challenge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    challenge = db.get(Challenge, challenge_id)
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    passed_sub = db.scalar(
        select(Submission).where(
            Submission.challenge_id == challenge_id,
            Submission.user_id == current_user.id,
            Submission.passed.is_(True),
        )
    )
    if not passed_sub:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must pass this challenge before claiming a certificate",
        )

    existing = db.scalar(
        select(Certificate).where(
            Certificate.user_id == current_user.id,
            Certificate.challenge_id == challenge_id,
        )
    )
    if existing:
        return existing

    digest = hashlib.sha256(f"qa-cert:{current_user.id}:{challenge_id}".encode()).hexdigest()[:16].upper()
    cert = Certificate(
        user_id=current_user.id,
        challenge_id=challenge_id,
        title=f"QuestArena Mastery: {challenge.title}",
        verification_code=f"QA-{digest}",
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert


@router.get("/certificates/verify/{verification_code}")
def verify_certificate(verification_code: str, db: Session = Depends(get_db)):
    cert = db.scalar(select(Certificate).where(Certificate.verification_code == verification_code.strip().upper()))
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")
    user = db.get(User, cert.user_id)
    return {
        "valid": True,
        "verification_code": cert.verification_code,
        "title": cert.title,
        "recipient_username": user.username if user else "unknown",
        "issued_at": cert.issued_at,
    }


@router.get("/me")
def get_my_portfolio(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    certs = list(
        db.scalars(
            select(Certificate).where(Certificate.user_id == current_user.id).order_by(Certificate.issued_at.desc())
        ).all()
    )
    badges = list(
        db.scalars(
            select(Badge)
            .join(UserBadge, UserBadge.badge_id == Badge.id)
            .where(UserBadge.user_id == current_user.id)
        ).all()
    )
    return {
        "username": current_user.username,
        "full_name": current_user.full_name,
        "xp": current_user.xp,
        "level": current_user.level,
        "streak_days": current_user.streak_days,
        "certificates": [CertificateOut.model_validate(c) for c in certs],
        "badges": [{"code": b.code, "name": b.name, "description": b.description} for b in badges],
    }

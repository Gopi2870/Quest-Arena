import hashlib
import html
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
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
    ch = db.get(Challenge, cert.challenge_id)
    uname = user.username if user else "unknown"
    return {
        "valid": True,
        "verification_code": cert.verification_code,
        "title": cert.title,
        "recipient_username": uname,
        "holder_username": uname,
        "challenge_id": cert.challenge_id,
        "challenge_title": ch.title if ch else "",
        "category": ch.category.value if ch else "",
        "issued_at": cert.issued_at,
    }


@router.get("/certificates/{verification_code}/printable")
def printable_certificate(verification_code: str, db: Session = Depends(get_db)):
    cert = db.scalar(select(Certificate).where(Certificate.verification_code == verification_code.strip().upper()))
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found")
    user = db.get(User, cert.user_id)
    safe_title = html.escape(cert.title)
    safe_user = html.escape(user.full_name or user.username if user else "Competitor")
    safe_code = html.escape(cert.verification_code)
    body = (
        "<!doctype html><html><head><meta charset='utf-8'><title>QuestArena Certificate</title></head>"
        "<body style='font-family:sans-serif;padding:40px;background:#0f172a;color:#f8fafc;'>"
        "<div style='max-width:720px;margin:auto;border:2px solid #6366f1;border-radius:16px;padding:32px;'>"
        f"<h1>QuestArena Verified Credential</h1><h2>{safe_title}</h2>"
        f"<p>Awarded to: <strong>{safe_user}</strong></p>"
        f"<p>Verification Code: <code>{safe_code}</code></p>"
        f"<p>Issued At: {cert.issued_at.isoformat()}</p>"
        "</div></body></html>"
    )
    return Response(content=body, media_type="text/html")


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


@router.get("/certificates/my", response_model=list[CertificateOut])
def list_my_certificates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Certificate)
            .where(Certificate.user_id == current_user.id)
            .order_by(Certificate.issued_at.desc())
        ).all()
    )


@router.get("/directory")
def search_portfolio_directory(
    q: str = Query(default="", max_length=80),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(User).where(User.is_active.is_(True))
    if q.strip():
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.username.ilike(needle), User.full_name.ilike(needle)))
    users = list(db.scalars(stmt.order_by(User.xp.desc(), User.id.asc()).limit(limit)).all())
    if not users:
        return []
    user_ids = [u.id for u in users]
    cert_counts = dict(
        db.execute(
            select(Certificate.user_id, func.count(Certificate.id))
            .where(Certificate.user_id.in_(user_ids))
            .group_by(Certificate.user_id)
        ).all()
    )
    badge_counts = dict(
        db.execute(
            select(UserBadge.user_id, func.count(UserBadge.id))
            .where(UserBadge.user_id.in_(user_ids))
            .group_by(UserBadge.user_id)
        ).all()
    )
    return [
        {
            "username": u.username,
            "full_name": u.full_name,
            "level": u.level,
            "xp": u.xp,
            "certificates_count": int(cert_counts.get(u.id, 0)),
            "badges_count": int(badge_counts.get(u.id, 0)),
        }
        for u in users
    ]

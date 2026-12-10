from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.challenge import Challenge, ChallengeParticipation, Submission
from app.models.gamification import XPTransaction
from app.models.user import User


def compute_challenge_conversion_funnel(db: Session, limit: int = 20) -> dict:
    """Compute registration -> submission -> pass conversion metrics from persisted records."""
    total_registrations = db.scalar(select(func.count(ChallengeParticipation.id))) or 0
    total_submissions = db.scalar(select(func.count(Submission.id))) or 0
    total_passed = db.scalar(select(func.count(Submission.id)).where(Submission.passed.is_(True))) or 0

    challenges = db.scalars(select(Challenge).order_by(Challenge.created_at.desc()).limit(limit)).all()
    per_challenge = []
    for ch in challenges:
        regs = (
            db.scalar(
                select(func.count(ChallengeParticipation.id)).where(
                    ChallengeParticipation.challenge_id == ch.id
                )
            )
            or 0
        )
        subs = (
            db.scalar(select(func.count(Submission.id)).where(Submission.challenge_id == ch.id)) or 0
        )
        passed = (
            db.scalar(
                select(func.count(Submission.id)).where(
                    Submission.challenge_id == ch.id, Submission.passed.is_(True)
                )
            )
            or 0
        )
        per_challenge.append(
            {
                "challenge_id": ch.id,
                "title": ch.title,
                "category": ch.category.value,
                "registrations": int(regs),
                "submissions": int(subs),
                "passed": int(passed),
                "submission_rate_percent": round((subs / regs) * 100.0, 2) if regs else 0.0,
                "pass_rate_percent": round((passed / subs) * 100.0, 2) if subs else 0.0,
            }
        )

    return {
        "overall": {
            "registrations": int(total_registrations),
            "submissions": int(total_submissions),
            "passed": int(total_passed),
            "submission_conversion_percent": round((total_submissions / total_registrations) * 100.0, 2)
            if total_registrations
            else 0.0,
            "pass_conversion_percent": round((total_passed / total_submissions) * 100.0, 2)
            if total_submissions
            else 0.0,
        },
        "challenges": per_challenge,
    }


def compute_participant_retention(db: Session) -> dict:
    """Compute participant activation & repeat-engagement metrics from persisted users & submissions."""
    total_users = db.scalar(select(func.count(User.id))) or 0
    submitters = db.execute(
        select(Submission.user_id, func.count(Submission.id)).group_by(Submission.user_id)
    ).all()
    activated_users = len(submitters)
    repeat_users = sum(1 for _uid, cnt in submitters if cnt >= 2)
    return {
        "total_users": int(total_users),
        "activated_users": activated_users,
        "repeat_users": repeat_users,
        "activation_rate_percent": round((activated_users / total_users) * 100.0, 2) if total_users else 0.0,
        "repeat_retention_percent": round((repeat_users / activated_users) * 100.0, 2)
        if activated_users
        else 0.0,
    }


def compute_xp_economy_report(db: Session) -> dict:
    """Aggregate XP minted, spent, and source distribution from the immutable XP ledger."""
    txs = db.scalars(select(XPTransaction)).all()
    minted = sum(t.amount for t in txs if t.amount > 0)
    burned = abs(sum(t.amount for t in txs if t.amount < 0))
    by_source: dict[str, int] = defaultdict(int)
    for t in txs:
        by_source[t.reason] += t.amount

    return {
        "total_transactions": len(txs),
        "total_xp_minted": int(minted),
        "total_xp_redeemed": int(burned),
        "net_circulating_xp": int(minted - burned),
        "by_source": dict(sorted(by_source.items(), key=lambda kv: kv[1], reverse=True)),
    }


def compute_category_accuracy(db: Session) -> list[dict]:
    """Compute average score and pass rate by challenge category."""
    rows = db.execute(
        select(
            Submission.category,
            func.count(Submission.id),
            func.avg(Submission.score),
        ).group_by(Submission.category)
    ).all()

    results = []
    for cat, total, avg_score in rows:
        passed = (
            db.scalar(
                select(func.count(Submission.id)).where(
                    Submission.category == cat, Submission.passed.is_(True)
                )
            )
            or 0
        )
        results.append(
            {
                "category": cat.value if hasattr(cat, "value") else str(cat),
                "submissions": int(total),
                "passed": int(passed),
                "pass_rate_percent": round((passed / total) * 100.0, 2) if total else 0.0,
                "average_score": round(float(avg_score or 0.0), 2),
            }
        )
    return results

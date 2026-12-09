import csv
import io
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.challenge import ChallengeCategory, Submission
from app.models.gamification import XPTransaction
from app.models.user import User


def build_user_timeline(db: Session, user: User, days: int = 30) -> list[dict[str, Any]]:
    """Aggregate daily submissions and XP earned over the trailing window."""
    cutoff = datetime.now(UTC) - timedelta(days=days)
    subs = list(
        db.scalars(
            select(Submission).where(Submission.user_id == user.id, Submission.submitted_at >= cutoff)
        ).all()
    )
    xp_txs = list(
        db.scalars(
            select(XPTransaction).where(XPTransaction.user_id == user.id, XPTransaction.created_at >= cutoff)
        ).all()
    )

    buckets: dict[str, dict[str, Any]] = defaultdict(lambda: {"submissions": 0, "passed": 0, "xp": 0})
    for s in subs:
        day = s.submitted_at.strftime("%Y-%m-%d")
        buckets[day]["submissions"] += 1
        if s.passed:
            buckets[day]["passed"] += 1
    for tx in xp_txs:
        day = tx.created_at.strftime("%Y-%m-%d")
        buckets[day]["xp"] += tx.amount

    return [{"date": day, **buckets[day]} for day in sorted(buckets.keys())]


def build_category_matrix(db: Session, user: User) -> list[dict[str, Any]]:
    subs = list(db.scalars(select(Submission).where(Submission.user_id == user.id)).all())
    matrix = []
    for cat in ChallengeCategory:
        cat_subs = [s for s in subs if s.category == cat]
        total = len(cat_subs)
        passed = sum(1 for s in cat_subs if s.passed)
        avg = round(sum(float(s.score) for s in cat_subs) / total, 1) if total > 0 else 0.0
        matrix.append(
            {
                "category": cat.value,
                "attempts": total,
                "passed": passed,
                "pass_rate": round((passed / total) * 100.0, 1) if total > 0 else 0.0,
                "average_score": avg,
            }
        )
    return matrix


def export_submissions_csv(db: Session, user: User) -> str:
    """Render user submissions as an RFC-4180 CSV string."""
    subs = list(
        db.scalars(
            select(Submission).where(Submission.user_id == user.id).order_by(Submission.submitted_at.desc())
        ).all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["submission_id", "challenge_id", "category", "score", "passed", "status", "submitted_at"])
    for s in subs:
        writer.writerow(
            [
                s.id,
                s.challenge_id,
                s.category.value,
                s.score,
                s.passed,
                s.status.value,
                s.submitted_at.isoformat(),
            ]
        )
    return buf.getvalue()

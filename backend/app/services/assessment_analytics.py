from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.challenge import Submission


def compute_challenge_analytics(db: Session, challenge_id: int) -> dict[str, Any]:
    """Aggregate submission statistics, pass rate, and per-question accuracy for a challenge."""
    subs = list(db.scalars(select(Submission).where(Submission.challenge_id == challenge_id)).all())
    if not subs:
        return {
            "challenge_id": challenge_id,
            "total_submissions": 0,
            "unique_participants": 0,
            "pass_rate_percent": 0.0,
            "average_score": 0.0,
            "highest_score": 0.0,
            "question_accuracy": {},
        }

    total = len(subs)
    passed = sum(1 for s in subs if s.passed)
    unique_users = len({s.user_id for s in subs})
    scores = [float(s.score) for s in subs]

    q_stats: dict[str, dict[str, int]] = {}
    for s in subs:
        breakdown = (s.feedback or {}).get("breakdown")
        if isinstance(breakdown, list):
            for item in breakdown:
                qid = str(item.get("question_id", ""))
                if not qid:
                    continue
                bucket = q_stats.setdefault(qid, {"correct": 0, "attempts": 0})
                bucket["attempts"] += 1
                if item.get("correct"):
                    bucket["correct"] += 1

    question_accuracy = {
        qid: round((vals["correct"] / vals["attempts"]) * 100.0, 1)
        for qid, vals in q_stats.items()
        if vals["attempts"] > 0
    }

    return {
        "challenge_id": challenge_id,
        "total_submissions": total,
        "unique_participants": unique_users,
        "pass_rate_percent": round((passed / total) * 100.0, 1),
        "average_score": round(sum(scores) / total, 2),
        "highest_score": round(max(scores), 2),
        "question_accuracy": question_accuracy,
    }

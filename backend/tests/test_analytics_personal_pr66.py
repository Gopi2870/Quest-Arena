from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.gamification import XPTransaction
from app.models.user import User, UserRole


def test_user_analytics_summary_and_difficulty_breakdown(client: TestClient, db_session: Session):
    assert client.get("/api/v1/analytics/user/summary").status_code == 401
    assert client.get("/api/v1/analytics/user/difficulty-breakdown").status_code == 401

    user = User(
        email="ana_pr66@questarena.dev",
        username="ana_pr66",
        full_name="Analytics PR66",
        hashed_password="h",
        role=UserRole.USER,
        xp=220,
        level=3,
        streak_days=4,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    c_easy = Challenge(
        title="Easy PR66",
        slug="easy-pr66",
        description="Easy",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=user.id,
    )
    c_hard = Challenge(
        title="Hard PR66",
        slug="hard-pr66",
        description="Hard",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.HARD,
        status=ChallengeStatus.PUBLISHED,
        creator_id=user.id,
    )
    db_session.add_all([c_easy, c_hard])
    db_session.commit()
    db_session.refresh(c_easy)
    db_session.refresh(c_hard)

    db_session.add_all([
        Submission(
            challenge_id=c_easy.id,
            user_id=user.id,
            category=ChallengeCategory.CODING,
            score=100.0,
            max_score=100.0,
            passed=True,
            status=SubmissionStatus.GRADED,
        ),
        Submission(
            challenge_id=c_hard.id,
            user_id=user.id,
            category=ChallengeCategory.CODING,
            score=40.0,
            max_score=100.0,
            passed=False,
            status=SubmissionStatus.GRADED,
        ),
        XPTransaction(user_id=user.id, amount=120, reason="Solved Easy", reference_key="pr66_win"),
        XPTransaction(user_id=user.id, amount=-20, reason="Reward Redeemed", reference_key="pr66_spend"),
    ])
    db_session.commit()

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role=user.role.value)}"}
    summary = client.get("/api/v1/analytics/user/summary", headers=headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_submissions"] == 2
    assert s["passed_submissions"] == 1
    assert s["pass_rate"] == 50.0
    assert s["average_score"] == 70.0
    assert s["challenges_completed"] == 1
    assert s["xp_earned_last_30_days"] == 120

    breakdown = client.get("/api/v1/analytics/user/difficulty-breakdown", headers=headers)
    assert breakdown.status_code == 200
    by_diff = {row["difficulty"]: row for row in breakdown.json()}
    assert by_diff["easy"]["pass_rate"] == 100.0
    assert by_diff["hard"]["pass_rate"] == 0.0

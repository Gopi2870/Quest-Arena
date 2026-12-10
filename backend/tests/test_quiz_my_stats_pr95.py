from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.quiz_session_pr14 import QuizSession
from app.models.user import User, UserRole


def test_quiz_my_stats(client: TestClient, db_session: Session):
    assert client.get("/api/v1/quiz/sessions/my-stats").status_code == 401

    user = User(
        email="qz_pr95@questarena.dev",
        username="qz_pr95",
        full_name="Quiz PR95",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role=user.role.value)}"}
    empty = client.get("/api/v1/quiz/sessions/my-stats", headers=headers)
    assert empty.status_code == 200
    assert empty.json()["total_sessions"] == 0

    ch = Challenge(
        title="PR95 Quiz",
        slug="pr95-quiz",
        description="Quiz test",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=user.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    now = datetime.now(UTC)
    db_session.add_all([
        QuizSession(
            challenge_id=ch.id,
            user_id=user.id,
            status="submitted",
            score=90.0,
            passed=True,
            question_order=["1"],
            saved_answers={"1": "A"},
            expires_at=now + timedelta(minutes=10),
        ),
        QuizSession(
            challenge_id=ch.id,
            user_id=user.id,
            status="submitted",
            score=30.0,
            passed=False,
            question_order=["1"],
            saved_answers={"1": "B"},
            expires_at=now + timedelta(minutes=10),
        ),
        QuizSession(
            challenge_id=ch.id,
            user_id=user.id,
            status="in_progress",
            score=0.0,
            passed=False,
            question_order=["1"],
            saved_answers={},
            expires_at=now + timedelta(minutes=10),
        ),
    ])
    db_session.commit()

    stats = client.get("/api/v1/quiz/sessions/my-stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json() == {
        "total_sessions": 3,
        "completed_sessions": 2,
        "in_progress_sessions": 1,
        "passed_sessions": 1,
        "pass_rate": 50.0,
        "average_score": 60.0,
        "best_score": 90.0,
    }

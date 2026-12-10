from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.quiz_session_pr14 import QuizSession
from app.models.user import User, UserRole


def test_timed_quiz_session_recovery_negative_marking_and_auto_submit(client, db_session: Session):
    user = User(
        email="quiz_pr14@questarena.dev",
        username="quiz_pr14",
        full_name="Quiz User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    ch = Challenge(
        title="Timed Negative Quiz",
        slug="timed-neg-quiz-pr14",
        description="Timed quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        time_limit_minutes=15,
        creator_id=user.id,
        config={
            "passing_score": 50,
            "questions": [
                {
                    "id": "q1",
                    "prompt": "2+2?",
                    "type": "single",
                    "options": ["3", "4"],
                    "correct_answer": "4",
                    "points": 10,
                    "negative_points": 5,
                },
                {
                    "id": "q2",
                    "prompt": "3*3?",
                    "type": "single",
                    "options": ["6", "9"],
                    "correct_answer": "9",
                    "points": 10,
                    "negative_points": 5,
                },
            ],
        },
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    token = create_access_token(user.id, user.role.value)

    # Start session -> correct_answer must NOT leak
    start = client.post(
        "/api/v1/quiz/sessions/start",
        json={"challenge_id": ch.id, "randomize": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert start.status_code == 201
    sid = start.json()["session_id"]
    assert "correct_answer" not in str(start.json()["questions"])

    # Save partial answer (q1 correct, q2 wrong -> 10 - 5 = 5 / 20 = 25%)
    save = client.put(
        f"/api/v1/quiz/sessions/{sid}/answers",
        json={"answers": {"q1": "4"}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert save.status_code == 200

    # Session recovery returns same session_id and saved_answers
    recover = client.post(
        "/api/v1/quiz/sessions/start",
        json={"challenge_id": ch.id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert recover.status_code == 201
    assert recover.json()["recovered"] is True
    assert recover.json()["session_id"] == sid
    assert recover.json()["saved_answers"] == {"q1": "4"}

    # Force expiry -> saving triggers auto_submitted
    qs = db_session.get(QuizSession, sid)
    qs.expires_at = datetime.now(UTC) - timedelta(seconds=5)
    db_session.commit()

    auto = client.put(
        f"/api/v1/quiz/sessions/{sid}/answers",
        json={"answers": {"q2": "6"}},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert auto.status_code == 200
    assert auto.json()["status"] == "auto_submitted"
    assert auto.json()["score"] == 25.0
    assert auto.json()["passed"] is False

    # Duplicate submit returns 409 Conflict
    dup = client.post(
        f"/api/v1/quiz/sessions/{sid}/submit",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dup.status_code == 409

from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_quiz_session_review_blocks_in_progress_and_returns_explanations_after_submit(client, db_session: Session):
    u1 = User(
        email="qr_u1_pr53@questarena.dev",
        username="qr_u1_pr53",
        full_name="QR1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="qr_u2_pr53@questarena.dev",
        username="qr_u2_pr53",
        full_name="QR2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    ch = Challenge(
        title="PR53 Review Quiz",
        slug="pr53-review-quiz",
        description="Quiz",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=80,
        time_limit_minutes=10,
        creator_id=u1.id,
        config={
            "questions": [
                {
                    "id": "q1",
                    "prompt": "Capital of France?",
                    "type": "single",
                    "options": ["Paris", "Lyon"],
                    "correct_answer": "Paris",
                    "explanation": "Paris is the capital.",
                }
            ]
        },
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    h1 = {"Authorization": f"Bearer {create_access_token(u1.id, u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(u2.id, u2.role.value)}"}

    start = client.post("/api/v1/quiz/sessions/start", json={"challenge_id": ch.id, "randomize": False}, headers=h1)
    assert start.status_code == 201
    sid = start.json()["session_id"]

    # Blocked while in_progress
    assert client.get(f"/api/v1/quiz/sessions/{sid}/review", headers=h1).status_code == 400

    # Submit
    assert (
        client.post(f"/api/v1/quiz/sessions/{sid}/submit", json={"answers": {"q1": "Paris"}}, headers=h1).status_code
        == 200
    )

    # Other user blocked (404); owner sees explanation
    assert client.get(f"/api/v1/quiz/sessions/{sid}/review", headers=h2).status_code == 404
    rev = client.get(f"/api/v1/quiz/sessions/{sid}/review", headers=h1)
    assert rev.status_code == 200
    assert rev.json()["items"][0]["correct_answer"] == "Paris"
    assert rev.json()["items"][0]["explanation"] == "Paris is the capital."

    my = client.get("/api/v1/quiz/sessions/my", headers=h1)
    assert my.status_code == 200
    assert len(my.json()) == 1

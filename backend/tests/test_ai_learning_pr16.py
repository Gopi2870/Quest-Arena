from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    ParticipationStatus,
)
from app.models.user import User, UserRole


def test_ai_recommendation_history_completed_exclusion_and_feedback(client, db_session: Session):
    user = User(
        email="ai_pr16@questarena.dev",
        username="ai_pr16",
        full_name="AI PR16",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    completed_ch = Challenge(
        title="Completed Challenge PR16",
        slug="completed-ch-pr16",
        description="Already done",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=50,
        creator_id=user.id,
    )
    open_ch = Challenge(
        title="Open Challenge PR16",
        slug="open-ch-pr16",
        description="Still open",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=user.id,
    )
    db_session.add_all([completed_ch, open_ch])
    db_session.commit()
    db_session.refresh(completed_ch)
    db_session.refresh(open_ch)

    db_session.add(
        ChallengeParticipation(
            challenge_id=completed_ch.id,
            user_id=user.id,
            status=ParticipationStatus.COMPLETED,
        )
    )
    db_session.commit()

    token = create_access_token(user.id, user.role.value)
    rec = client.get("/api/v1/ai/recommendations?limit=10", headers={"Authorization": f"Bearer {token}"})
    assert rec.status_code == 200
    body = rec.json()
    rec_ids = [r["challenge_id"] for r in body["recommendations"]]
    assert completed_ch.id not in rec_ids
    assert open_ch.id in rec_ids

    hist = client.get("/api/v1/ai/recommendations/history", headers={"Authorization": f"Bearer {token}"})
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    fb = client.post(
        "/api/v1/ai/recommendations/feedback",
        json={"interaction_id": body["interaction_id"], "rating": 5, "helpful": True, "notes": "Accurate match"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert fb.status_code == 201
    assert fb.json()["rating"] == 5

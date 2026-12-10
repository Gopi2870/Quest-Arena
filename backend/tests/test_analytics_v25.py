from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    Submission,
    SubmissionStatus,
)
from app.models.gamification import XPTransaction
from app.models.user import User, UserRole


def test_analytics_v25_funnel_retention_xp_economy_and_csv(client, db_session: Session):
    admin = User(
        email="an_v25_admin@questarena.dev",
        username="an_v25_admin",
        full_name="Analytics Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    u1 = User(
        email="an_v25_u1@questarena.dev",
        username="an_v25_u1",
        full_name="Analytics User 1",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, u1])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(u1)

    ch = Challenge(
        title="DP Grid",
        slug="dp-grid-v25",
        description="Grid paths",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=150,
        creator_id=admin.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add(ChallengeParticipation(challenge_id=ch.id, user_id=u1.id))
    db_session.add_all(
        [
            Submission(
                challenge_id=ch.id,
                user_id=u1.id,
                category=ChallengeCategory.CODING,
                payload={"code": "pass"},
                score=100.0,
                passed=True,
                status=SubmissionStatus.GRADED,
            ),
            Submission(
                challenge_id=ch.id,
                user_id=u1.id,
                category=ChallengeCategory.CODING,
                payload={"code": "fail"},
                score=40.0,
                passed=False,
                status=SubmissionStatus.GRADED,
            ),
        ]
    )
    db_session.add_all(
        [
            XPTransaction(user_id=u1.id, amount=150, reason="challenge_pass", reference_key="v25-1"),
            XPTransaction(user_id=u1.id, amount=-50, reason="reward_redeem", reference_key="v25-2"),
        ]
    )
    db_session.commit()

    funnel = client.get("/api/v1/analytics/v2/conversion-funnel")
    assert funnel.status_code == 200
    assert funnel.json()["overall"]["registrations"] >= 1
    assert funnel.json()["overall"]["submissions"] >= 2

    cat_acc = client.get("/api/v1/analytics/v2/category-accuracy")
    assert cat_acc.status_code == 200
    assert any(c["category"] == "coding" for c in cat_acc.json()["categories"])

    admin_token = create_access_token(admin.id, admin.role.value)
    retention = client.get(
        "/api/v1/analytics/v2/retention",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert retention.status_code == 200
    assert retention.json()["repeat_users"] >= 1

    economy = client.get(
        "/api/v1/analytics/v2/xp-economy",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert economy.status_code == 200
    assert economy.json()["total_xp_minted"] >= 150
    assert economy.json()["total_xp_redeemed"] >= 50

    csv_resp = client.get(
        "/api/v1/analytics/v2/export/platform.csv",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert csv_resp.status_code == 200
    assert "category,submissions,passed" in csv_resp.text

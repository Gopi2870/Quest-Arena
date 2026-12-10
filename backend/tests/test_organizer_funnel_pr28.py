from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import (
    Challenge,
    ChallengeCategory,
    ChallengeDifficulty,
    ChallengeParticipation,
    ChallengeStatus,
    ParticipationStatus,
    Submission,
    SubmissionStatus,
)
from app.models.user import User, UserRole


def test_organizer_challenge_funnel_auth_and_csv_export(client, db_session: Session):
    org = User(
        email="org_pr28@questarena.dev",
        username="org_pr28",
        full_name="Organizer PR28",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    p1 = User(
        email="p1_pr28@questarena.dev",
        username="p1_pr28",
        full_name="Player 1",
        hashed_password="h",
        role=UserRole.USER,
    )
    p2 = User(
        email="p2_pr28@questarena.dev",
        username="p2_pr28",
        full_name="Player 2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([org, p1, p2])
    db_session.commit()
    db_session.refresh(org)
    db_session.refresh(p1)
    db_session.refresh(p2)

    ch = Challenge(
        title="PR28 Funnel Challenge",
        slug="pr28-funnel-ch",
        description="Funnel test",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=100,
        creator_id=org.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add_all(
        [
            ChallengeParticipation(challenge_id=ch.id, user_id=p1.id, status=ParticipationStatus.COMPLETED),
            ChallengeParticipation(challenge_id=ch.id, user_id=p2.id, status=ParticipationStatus.REGISTERED),
            Submission(
                challenge_id=ch.id,
                user_id=p1.id,
                category=ChallengeCategory.QUIZ,
                payload={"answers": {}},
                status=SubmissionStatus.GRADED,
                score=92.0,
                passed=True,
            ),
        ]
    )
    db_session.commit()

    org_h = {"Authorization": f"Bearer {create_access_token(org.id, org.role.value)}"}
    p1_h = {"Authorization": f"Bearer {create_access_token(p1.id, p1.role.value)}"}

    # Non-creator blocked (403)
    assert client.get(f"/api/v1/analytics/v2/organizer/challenges/{ch.id}/funnel", headers=p1_h).status_code == 403
    assert client.get(f"/api/v1/analytics/v2/organizer/challenges/{ch.id}/export", headers=p1_h).status_code == 403

    funnel = client.get(f"/api/v1/analytics/v2/organizer/challenges/{ch.id}/funnel", headers=org_h)
    assert funnel.status_code == 200
    f = funnel.json()
    assert f["registered_count"] == 2
    assert f["submitted_users_count"] == 1
    assert f["passed_users_count"] == 1
    assert f["pass_rate_percent"] == 100.0
    assert f["drop_off_rate_percent"] == 50.0
    assert f["average_score"] == 92.0

    csv_res = client.get(f"/api/v1/analytics/v2/organizer/challenges/{ch.id}/export", headers=org_h)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "p1_pr28" in csv_res.text
    assert "92.0" in csv_res.text

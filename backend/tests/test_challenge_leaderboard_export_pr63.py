from fastapi.testclient import TestClient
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


def test_challenge_leaderboard_and_participants_csv_export(client: TestClient, db_session: Session):
    assert client.get("/api/v1/challenges/999999/leaderboard").status_code == 404
    assert client.get("/api/v1/challenges/999999/participants/export").status_code == 401

    org = User(
        email="org_pr63@questarena.dev",
        username="org_pr63",
        full_name="Organizer PR63",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    p1 = User(
        email="p1_pr63@questarena.dev",
        username="p1_pr63",
        full_name="P1 PR63",
        hashed_password="h",
        role=UserRole.USER,
    )
    p2 = User(
        email="p2_pr63@questarena.dev",
        username="p2_pr63",
        full_name="P2 PR63",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([org, p1, p2])
    db_session.commit()
    db_session.refresh(org)
    db_session.refresh(p1)
    db_session.refresh(p2)

    ch = Challenge(
        title="PR63 Coding Sprint",
        slug="pr63-coding-sprint",
        description="Test challenge",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=org.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add_all([
        ChallengeParticipation(challenge_id=ch.id, user_id=p1.id, status=ParticipationStatus.COMPLETED),
        ChallengeParticipation(challenge_id=ch.id, user_id=p2.id, status=ParticipationStatus.REGISTERED),
        Submission(
            challenge_id=ch.id,
            user_id=p1.id,
            category=ChallengeCategory.CODING,
            score=95.0,
            max_score=100.0,
            passed=True,
            status=SubmissionStatus.GRADED,
        ),
        Submission(
            challenge_id=ch.id,
            user_id=p2.id,
            category=ChallengeCategory.CODING,
            score=60.0,
            max_score=100.0,
            passed=False,
            status=SubmissionStatus.GRADED,
        ),
    ])
    db_session.commit()

    lb = client.get(f"/api/v1/challenges/{ch.id}/leaderboard")
    assert lb.status_code == 200
    rows = lb.json()
    assert len(rows) == 2
    assert rows[0]["username"] == "p1_pr63"
    assert rows[0]["rank"] == 1
    assert rows[0]["best_score"] == 95.0

    h_p1 = {"Authorization": f"Bearer {create_access_token(str(p1.id), role=p1.role.value)}"}
    assert client.get(f"/api/v1/challenges/{ch.id}/participants/export", headers=h_p1).status_code == 403

    h_org = {"Authorization": f"Bearer {create_access_token(str(org.id), role=org.role.value)}"}
    csv_resp = client.get(f"/api/v1/challenges/{ch.id}/participants/export", headers=h_org)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    body = csv_resp.text
    assert "user_id,username,email,participation_status,best_score,registered_at" in body
    assert "p1_pr63" in body
    assert "95.0" in body

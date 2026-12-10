from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.certificate import Certificate
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.user import User, UserRole


def test_portfolio_my_certificates_and_directory(client: TestClient, db_session: Session):
    assert client.get("/api/v1/portfolio/certificates/my").status_code == 401

    u1 = User(
        email="port1_pr84@questarena.dev",
        username="port1_pr84",
        full_name="Alice Quantum",
        hashed_password="h",
        role=UserRole.USER,
        xp=500,
        level=5,
        is_active=True,
    )
    u2 = User(
        email="port2_pr84@questarena.dev",
        username="port2_pr84",
        full_name="Bob Linear",
        hashed_password="h",
        role=UserRole.USER,
        xp=100,
        level=2,
        is_active=True,
    )
    u_inact = User(
        email="port3_pr84@questarena.dev",
        username="port3_pr84",
        full_name="Hidden Inactive",
        hashed_password="h",
        role=UserRole.USER,
        xp=999,
        is_active=False,
    )
    db_session.add_all([u1, u2, u_inact])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    ch = Challenge(
        title="PR84 Cert Challenge",
        slug="pr84-cert-challenge",
        description="Test",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.MEDIUM,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add(
        Certificate(
            user_id=u1.id,
            challenge_id=ch.id,
            title="QuestArena Mastery: PR84",
            verification_code="QA-PR84TEST",
        )
    )
    db_session.commit()

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    certs = client.get("/api/v1/portfolio/certificates/my", headers=h1)
    assert certs.status_code == 200
    assert len(certs.json()) == 1
    assert certs.json()[0]["verification_code"] == "QA-PR84TEST"

    directory = client.get("/api/v1/portfolio/directory")
    assert directory.status_code == 200
    rows = directory.json()
    assert [r["username"] for r in rows] == ["port1_pr84", "port2_pr84"]
    assert rows[0]["certificates_count"] == 1

    filtered = client.get("/api/v1/portfolio/directory?q=Quantum").json()
    assert len(filtered) == 1
    assert filtered[0]["username"] == "port1_pr84"

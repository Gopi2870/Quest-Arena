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
from app.models.user import User, UserRole


def test_certificate_verification_printable_html_and_skill_endorsement(client, db_session: Session):
    holder = User(
        email="cert_holder@questarena.dev",
        username="cert_holder",
        full_name="Cert <script>Holder</script>",
        hashed_password="h",
        role=UserRole.USER,
    )
    endorser = User(
        email="endorser_pr27@questarena.dev",
        username="endorser_pr27",
        full_name="Endorser",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([holder, endorser])
    db_session.commit()
    db_session.refresh(holder)
    db_session.refresh(endorser)

    ch = Challenge(
        title="PR27 Graph Mastery",
        slug="pr27-graph-mastery",
        description="Graphs",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.HARD,
        status=ChallengeStatus.PUBLISHED,
        xp_reward=200,
        creator_id=holder.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)

    db_session.add(
        Submission(
            challenge_id=ch.id,
            user_id=holder.id,
            category=ChallengeCategory.CODING,
            payload={"code": "print(1)"},
            status=SubmissionStatus.GRADED,
            score=100.0,
            passed=True,
        )
    )
    db_session.commit()

    h_holder = {"Authorization": f"Bearer {create_access_token(holder.id, holder.role.value)}"}
    h_endorser = {"Authorization": f"Bearer {create_access_token(endorser.id, endorser.role.value)}"}

    issued = client.post(f"/api/v1/portfolio/certificates/issue/{ch.id}", headers=h_holder)
    assert issued.status_code == 201
    code = issued.json()["verification_code"]

    verify = client.get(f"/api/v1/portfolio/certificates/verify/{code}")
    assert verify.status_code == 200
    v = verify.json()
    assert v["valid"] is True
    assert v["holder_username"] == "cert_holder"
    assert v["recipient_username"] == "cert_holder"
    assert v["challenge_title"] == "PR27 Graph Mastery"

    printable = client.get(f"/api/v1/portfolio/certificates/{code}/printable")
    assert printable.status_code == 200
    assert "text/html" in printable.headers["content-type"]
    assert "<script>" not in printable.text
    assert "&lt;script&gt;Holder&lt;/script&gt;" in printable.text

    # Configure public skills & test endorsement
    assert (
        client.put(
            "/api/v1/portfolio/settings",
            json={"is_public": True, "headline": "Algorithms", "skills": ["Python", "Graphs"]},
            headers=h_holder,
        ).status_code
        == 200
    )

    assert (
        client.post(
            "/api/v1/portfolio/public/cert_holder/endorse-skill",
            json={"skill": "Python"},
            headers=h_holder,
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/portfolio/public/cert_holder/endorse-skill",
            json={"skill": "Rust"},
            headers=h_endorser,
        ).status_code
        == 404
    )
    ok = client.post(
        "/api/v1/portfolio/public/cert_holder/endorse-skill",
        json={"skill": "Python"},
        headers=h_endorser,
    )
    assert ok.status_code == 200
    assert ok.json()["endorsed"] is True

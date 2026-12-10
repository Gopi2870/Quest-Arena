from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.ai_log import AIInteractionLog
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


def test_batch9_cross_user_and_privacy_boundaries(client: TestClient, db_session: Session):
    u1 = User(
        email="b9s1@questarena.dev",
        username="b9s1",
        full_name="B9 Sec 1",
        hashed_password="h",
        role=UserRole.USER,
        is_active=True,
    )
    u2 = User(
        email="b9s2@questarena.dev",
        username="b9s2",
        full_name="B9 Sec 2",
        hashed_password="h",
        role=UserRole.USER,
        is_active=True,
    )
    u_inact = User(
        email="b9sinact@questarena.dev",
        username="b9sinact",
        full_name="B9 Inactive",
        hashed_password="h",
        role=UserRole.USER,
        is_active=False,
    )
    db_session.add_all([u1, u2, u_inact])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    # 1. Question bank author isolation
    q = client.post(
        "/api/v1/question-bank",
        json={
            "category": "quiz",
            "difficulty": "easy",
            "topic": "security",
            "prompt": "U1 private authored question?",
            "options": ["A", "B"],
            "correct_answer": "A",
        },
        headers=h1,
    ).json()
    assert client.delete(f"/api/v1/question-bank/{q['id']}", headers=h2).status_code == 403
    assert client.get("/api/v1/question-bank/my", headers=h2).json() == []

    # 2. Gamification ledger isolation
    db_session.add(XPTransaction(user_id=u1.id, amount=100, reason="U1 Bonus", reference_key="b9s_u1"))
    db_session.commit()
    assert client.get("/api/v1/gamification/ledger/history", headers=h2).json()["total"] == 0

    # 3. Organization summary & member search isolation
    org = client.post(
        "/api/v1/organizations",
        json={"name": "B9 Sec Org", "description": "Restricted"},
        headers=h1,
    ).json()
    assert client.get(f"/api/v1/organizations/{org['id']}/summary", headers=h2).status_code == 403
    assert client.get(f"/api/v1/organizations/{org['id']}/members/search", headers=h2).status_code == 403

    # 4. Portfolio directory hides inactive users and sensitive fields
    dir_rows = client.get("/api/v1/portfolio/directory").json()
    assert all(r["username"] != "b9sinact" for r in dir_rows)
    assert all("email" not in r and "hashed_password" not in r for r in dir_rows)

    # 5. AI & Design submission isolation
    db_session.add(
        AIInteractionLog(
            user_id=u1.id,
            action="code_review",
            provider="heuristic-ast",
            prompt_summary="U1 secret",
            response_payload={"quality_score": 90},
        )
    )
    ch = Challenge(
        title="B9 Design Ch",
        slug="b9-design-ch",
        description="Test",
        category=ChallengeCategory.DESIGN,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)
    db_session.add(
        Submission(
            challenge_id=ch.id,
            user_id=u1.id,
            category=ChallengeCategory.DESIGN,
            score=80.0,
            max_score=100.0,
            passed=True,
            status=SubmissionStatus.REVIEWED,
        )
    )
    db_session.commit()

    assert client.get("/api/v1/ai/my-interactions", headers=h2).json() == []
    assert client.get("/api/v1/designs/submissions/my", headers=h2).json() == []

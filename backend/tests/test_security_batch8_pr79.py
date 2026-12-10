from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.snippet import CodeSnippet
from app.models.solution import SharedSolution
from app.models.user import User, UserRole


def test_batch8_cross_user_and_privacy_boundaries(client: TestClient, db_session: Session):
    u1 = User(
        email="b8s1@questarena.dev",
        username="b8s1",
        full_name="B8 Sec 1",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="b8s2@questarena.dev",
        username="b8s2",
        full_name="B8 Sec 2",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    # 1. Study room summary requires membership
    room = client.post(
        "/api/v1/study-rooms",
        json={"title": "Private Study PR79", "topic": "Security", "max_participants": 5},
        headers=h1,
    ).json()
    assert client.get(f"/api/v1/study-rooms/{room['id']}/summary", headers=h2).status_code == 403

    # 2. Private snippet hidden from /popular and protected from cross-user edit/delete
    snip = CodeSnippet(user_id=u1.id, title="Secret Algo PR79", language="python", code="x=42", is_public=False)
    db_session.add(snip)
    db_session.commit()
    db_session.refresh(snip)
    popular_titles = [s["title"] for s in client.get("/api/v1/snippets/popular").json()]
    assert "Secret Algo PR79" not in popular_titles
    assert client.patch(f"/api/v1/snippets/{snip.id}", json={"title": "Hijacked"}, headers=h2).status_code == 403
    assert client.delete(f"/api/v1/snippets/{snip.id}", headers=h2).status_code == 403

    # 3. Solution author isolation
    ch = Challenge(
        title="PR79 Sol Challenge",
        slug="pr79-sol-challenge",
        description="Test",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u1.id,
    )
    db_session.add(ch)
    db_session.commit()
    db_session.refresh(ch)
    sol = SharedSolution(
        challenge_id=ch.id,
        author_id=u1.id,
        title="U1 Editorial",
        language="python",
        code_or_notes="print(1)",
    )
    db_session.add(sol)
    db_session.commit()
    db_session.refresh(sol)
    assert client.patch(f"/api/v1/solutions/{sol.id}", json={"title": "Stolen"}, headers=h2).status_code == 403
    assert client.delete(f"/api/v1/solutions/{sol.id}", headers=h2).status_code == 403

    # 4. Webhook isolation
    ep = client.post(
        "/api/v1/webhooks",
        json={"url": "https://example.com/pr79", "events": ["xp.awarded"]},
        headers=h1,
    ).json()
    assert client.get(f"/api/v1/webhooks/{ep['id']}/health", headers=h2).status_code == 404
    assert client.post(f"/api/v1/webhooks/{ep['id']}/rotate-secret", headers=h2).status_code == 404
    assert client.delete(f"/api/v1/webhooks/{ep['id']}", headers=h2).status_code == 404

    # 5. Billing isolation
    assert client.post("/api/v1/billing/checkout", json={"tier": "pro"}, headers=h1).status_code == 200
    u2_sum = client.get("/api/v1/billing/summary", headers=h2).json()
    assert u2_sum["tier"] == "free"
    assert u2_sum["total_invoices"] == 0
    assert u2_sum["total_spent_cents"] == 0

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_ai_my_interactions_and_summary(client: TestClient, db_session: Session):
    assert client.get("/api/v1/ai/my-interactions").status_code == 401
    assert client.get("/api/v1/ai/my-summary").status_code == 401

    u1 = User(
        email="ai1_pr85@questarena.dev",
        username="ai1_pr85",
        full_name="AI One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="ai2_pr85@questarena.dev",
        username="ai2_pr85",
        full_name="AI Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    assert (
        client.post(
            "/api/v1/ai/code-review",
            json={"code": "def add(a, b):\n    return a + b\n", "language": "python"},
            headers=h1,
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/ai/code-review",
            json={"code": "print('hi')", "language": "python"},
            headers=h2,
        ).status_code
        == 200
    )

    hist = client.get("/api/v1/ai/my-interactions?action=code_review", headers=h1)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["action"] == "code_review"

    summary = client.get("/api/v1/ai/my-summary", headers=h1)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_interactions"] == 1
    assert s["by_action"] == {"code_review": 1}
    assert s["by_provider"] == {"heuristic-ast": 1}

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.snippet import CodeSnippet
from app.models.user import User, UserRole


def test_snippets_popular_and_stats(client: TestClient, db_session: Session):
    user = User(
        email="snip_pr72@questarena.dev",
        username="snip_pr72",
        full_name="Snip PR72",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    s_py = CodeSnippet(user_id=user.id, title="Py Graph", language="python", code="print(1)", is_public=True)
    s_js = CodeSnippet(user_id=user.id, title="JS Tree", language="javascript", code="console.log(1)", is_public=True)
    s_priv = CodeSnippet(user_id=user.id, title="Secret", language="python", code="x=1", is_public=False)
    db_session.add_all([s_py, s_js, s_priv])
    db_session.commit()
    db_session.refresh(s_py)

    headers = {"Authorization": f"Bearer {create_access_token(str(user.id), role=user.role.value)}"}
    fork_resp = client.post(f"/api/v1/snippets/{s_py.id}/fork", headers=headers)
    assert fork_resp.status_code == 201

    popular = client.get("/api/v1/snippets/popular")
    assert popular.status_code == 200
    items = popular.json()
    assert items[0]["id"] == s_py.id
    assert items[0]["forks_count"] == 1
    assert all(item["title"] != "Secret" for item in items)

    js_only = client.get("/api/v1/snippets/popular?language=javascript").json()
    assert len(js_only) == 1
    assert js_only[0]["title"] == "JS Tree"

    stats = client.get("/api/v1/snippets/stats")
    assert stats.status_code == 200
    st = stats.json()
    assert st["total_public_snippets"] == 3
    assert st["total_forks"] == 1
    assert st["by_language"] == {"python": 2, "javascript": 1}

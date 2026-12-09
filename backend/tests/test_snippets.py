def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_playground_snippets_create_fork_and_delete(client):
    h1 = _reg(client, "sn1@questarena.dev", "snip_author")
    h2 = _reg(client, "sn2@questarena.dev", "snip_forker")

    created = client.post(
        "/api/v1/snippets",
        json={"title": "Binary Search Template", "language": "python", "code": "def bs(a, x): return 0"},
        headers=h1,
    )
    assert created.status_code == 201
    sid = created.json()["id"]

    forked = client.post(f"/api/v1/snippets/{sid}/fork", headers=h2)
    assert forked.status_code == 201
    assert forked.json()["title"].startswith("Fork of")

    assert len(client.get("/api/v1/snippets").json()) == 2
    assert client.delete(f"/api/v1/snippets/{sid}", headers=h2).status_code == 403
    assert client.delete(f"/api/v1/snippets/{sid}", headers=h1).status_code == 204

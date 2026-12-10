def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_playground_templates_snippet_filtering_and_ownership(client):
    # 1. Starter templates endpoint + language filter
    all_tmpls = client.get("/api/v1/snippets/templates")
    assert all_tmpls.status_code == 200
    assert len(all_tmpls.json()) >= 4

    py_tmpls = client.get("/api/v1/snippets/templates?language=python")
    assert py_tmpls.status_code == 200
    assert len(py_tmpls.json()) >= 1
    assert all(t["language"] == "python" for t in py_tmpls.json())

    h_a = _reg(client, "snip_a@questarena.dev", "snip_a")
    h_b = _reg(client, "snip_b@questarena.dev", "snip_b")

    # 2. Private snippet created by user A
    created = client.post(
        "/api/v1/snippets",
        json={
            "title": "Secret Dijkstra",
            "language": "python",
            "code": "print('dijkstra')",
            "is_public": False,
        },
        headers=h_a,
    )
    assert created.status_code == 201
    snip_id = created.json()["id"]

    # User B cannot see private snippet in public feed or patch it
    feed_b = client.get("/api/v1/snippets", headers=h_b).json()
    assert all(s["id"] != snip_id for s in feed_b)

    bad_patch = client.patch(
        f"/api/v1/snippets/{snip_id}",
        json={"title": "Hijacked"},
        headers=h_b,
    )
    assert bad_patch.status_code == 403

    # User A sees it in /snippets/my and updates it to public
    my_a = client.get("/api/v1/snippets/my", headers=h_a)
    assert my_a.status_code == 200
    assert any(s["id"] == snip_id for s in my_a.json())

    patched = client.patch(
        f"/api/v1/snippets/{snip_id}",
        json={"title": "Public Dijkstra", "is_public": True},
        headers=h_a,
    )
    assert patched.status_code == 200
    assert patched.json()["is_public"] is True

    # Filter by language & query
    filtered = client.get("/api/v1/snippets?language=python&q=Dijkstra", headers=h_b)
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["id"] == snip_id

    # User B forks it
    forked = client.post(f"/api/v1/snippets/{snip_id}/fork", headers=h_b)
    assert forked.status_code == 201
    assert forked.json()["title"] == "Fork of Public Dijkstra"

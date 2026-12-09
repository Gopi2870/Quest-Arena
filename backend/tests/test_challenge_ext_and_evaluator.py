def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_bookmarks_comments_and_evaluator_workspace(client):
    creator_h = _reg(client, "orgz@questarena.dev", "orgz")
    player_h = _reg(client, "ply@questarena.dev", "ply")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Design System Cards",
            "description": "Create accessible card components.",
            "category": "design",
        },
        headers=creator_h,
    ).json()

    # Bookmark toggle on/off
    b1 = client.post(f"/api/v1/challenges/{ch['id']}/bookmark", headers=player_h)
    assert b1.json()["bookmarked"] is True
    assert len(client.get("/api/v1/challenges/bookmarks/my", headers=player_h).json()) == 1
    b2 = client.post(f"/api/v1/challenges/{ch['id']}/bookmark", headers=player_h)
    assert b2.json()["bookmarked"] is False

    # Comments + upvote
    c1 = client.post(
        f"/api/v1/challenges/{ch['id']}/comments",
        json={"body": "Should we include dark mode tokens?"},
        headers=player_h,
    )
    assert c1.status_code == 201
    up = client.post(f"/api/v1/challenges/comments/{c1.json()['id']}/upvote", headers=creator_h)
    assert up.json()["upvotes"] == 1
    assert len(client.get(f"/api/v1/challenges/{ch['id']}/comments").json()) == 1

    # Design submission appears in evaluator pending queue
    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"design_url": "https://figma.com/file/cards", "notes": "WCAG AA"}},
        headers=player_h,
    )
    pending = client.get("/api/v1/evaluator/pending-designs", headers=creator_h)
    assert pending.status_code == 200
    assert len(pending.json()) == 1

    # Organizer overview
    overview = client.get("/api/v1/evaluator/organizer/overview", headers=creator_h)
    assert overview.status_code == 200
    assert overview.json()["challenges_count"] == 1
    assert overview.json()["total_submissions"] == 1

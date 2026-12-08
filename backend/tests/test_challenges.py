def _auth_header(client, email="creator@questarena.dev", username="creator_q"):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_challenge_crud_all_categories_and_filtering(client):
    headers = _auth_header(client)

    categories = ["coding", "quiz", "aptitude", "design"]
    created_ids = []
    for cat in categories:
        res = client.post(
            "/api/v1/challenges",
            json={
                "title": f"{cat.title()} Mastery Challenge",
                "description": f"Complete the {cat} challenge to earn XP.",
                "category": cat,
                "difficulty": "medium",
                "xp_reward": 150,
                "time_limit_minutes": 25,
            },
            headers=headers,
        )
        assert res.status_code == 201
        created_ids.append(res.json()["id"])

    # List all
    all_res = client.get("/api/v1/challenges")
    assert all_res.status_code == 200
    assert len(all_res.json()) == 4

    # Filter by category
    coding_res = client.get("/api/v1/challenges?category=coding")
    assert coding_res.status_code == 200
    assert len(coding_res.json()) == 1
    assert coding_res.json()[0]["category"] == "coding"

    # Search
    search_res = client.get("/api/v1/challenges?search=Design")
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # Update by non-owner forbidden
    other_headers = _auth_header(client, "other@questarena.dev", "other_q")
    forb = client.patch(
        f"/api/v1/challenges/{created_ids[0]}",
        json={"title": "Hacked Title"},
        headers=other_headers,
    )
    assert forb.status_code == 403

    # Update by owner succeeds
    upd = client.patch(
        f"/api/v1/challenges/{created_ids[0]}",
        json={"xp_reward": 250},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["xp_reward"] == 250


def test_challenge_registration_and_submission_limits(client):
    creator_headers = _auth_header(client, "c2@questarena.dev", "creator2")
    player_headers = _auth_header(client, "p2@questarena.dev", "player2")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Two Sum Coding",
            "description": "Solve the classic two sum problem.",
            "category": "coding",
            "max_attempts": 2,
        },
        headers=creator_headers,
    ).json()

    # Register twice (idempotent)
    r1 = client.post(f"/api/v1/challenges/{ch['id']}/register", headers=player_headers)
    r2 = client.post(f"/api/v1/challenges/{ch['id']}/register", headers=player_headers)
    assert r1.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    # My participations
    my_p = client.get("/api/v1/challenges/my/participations", headers=player_headers)
    assert my_p.status_code == 200
    assert len(my_p.json()) == 1

    # Submissions up to max_attempts=2
    s1 = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(1)"}},
        headers=player_headers,
    )
    assert s1.status_code == 201
    assert s1.json()["attempt_number"] == 1

    s2 = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(2)"}},
        headers=player_headers,
    )
    assert s2.status_code == 201
    assert s2.json()["attempt_number"] == 2

    s3 = client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(3)"}},
        headers=player_headers,
    )
    assert s3.status_code == 400

from app.models.challenge import ChallengeStatus, Submission, SubmissionStatus


def test_templates_versions_and_prerequisites_lifecycle(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "org_v3@questarena.dev",
            "username": "orgv3",
            "password": "Password123!",
            "full_name": "Organizer V3",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # 1. Create a reusable template
    tpl_res = client.post(
        "/api/v1/challenges/templates",
        json={
            "name": "Graph Algorithms Blueprint",
            "category": "coding",
            "difficulty": "medium",
            "description": "Solve shortest path or traversal problems.",
            "default_rules": "Standard time & memory limits apply.",
            "default_config": {"language": "python", "time_limit_ms": 2000},
            "max_xp": 200,
        },
        headers=headers,
    )
    assert tpl_res.status_code == 201
    tpl_id = tpl_res.json()["id"]

    list_res = client.get("/api/v1/challenges/templates?category=coding", headers=headers)
    assert list_res.status_code == 200
    assert any(t["id"] == tpl_id for t in list_res.json())

    # 2. Instantiate two challenges from the template
    c1 = client.post(
        f"/api/v1/challenges/templates/{tpl_id}/instantiate",
        json={"title": "BFS Warmup", "publish": True},
        headers=headers,
    )
    assert c1.status_code == 201
    c1_id = c1.json()["id"]
    assert c1.json()["version_number"] == 1

    c2 = client.post(
        f"/api/v1/challenges/templates/{tpl_id}/instantiate",
        json={"title": "Dijkstra Boss", "publish": True, "max_xp": 350},
        headers=headers,
    )
    assert c2.status_code == 201
    c2_id = c2.json()["id"]

    # 3. Create v2 snapshot on c2
    v2 = client.post(
        f"/api/v1/challenges/{c2_id}/versions",
        json={"change_summary": "Clarified edge weight constraints"},
        headers=headers,
    )
    assert v2.status_code == 201
    assert v2.json()["version_number"] == 2

    versions = client.get(f"/api/v1/challenges/{c2_id}/versions", headers=headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 2

    # 4. Add prerequisite: c2 requires >= 60 on c1
    prereq = client.post(
        f"/api/v1/challenges/{c2_id}/prerequisites",
        json={"prerequisite_challenge_id": c1_id, "min_score": 60},
        headers=headers,
    )
    assert prereq.status_code == 201

    chk_before = client.get(f"/api/v1/challenges/{c2_id}/prerequisites/check", headers=headers)
    assert chk_before.status_code == 200
    assert chk_before.json()["eligible"] is False
    assert len(chk_before.json()["unmet_prerequisites"]) == 1

    # Record a qualifying submission on c1
    user_id = reg.json()["user"]["id"]
    sub = Submission(
        challenge_id=c1_id,
        user_id=user_id,
        category="coding",
        status=SubmissionStatus.GRADED,
        score=85.0,
        payload={"language": "python", "code": "print(1)"},
    )
    db_session.add(sub)
    db_session.commit()

    chk_after = client.get(f"/api/v1/challenges/{c2_id}/prerequisites/check", headers=headers)
    assert chk_after.status_code == 200
    assert chk_after.json()["eligible"] is True
    assert ChallengeStatus.PUBLISHED.value == "published"

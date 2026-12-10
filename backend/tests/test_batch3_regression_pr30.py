def _reg(client, email: str, username: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}, data["user"]["id"]


def test_batch3_cross_subsystem_regression(client):
    h1, _ = _reg(client, "b3_u1@questarena.dev", "b3_u1")
    h2, u2_id = _reg(client, "b3_u2@questarena.dev", "b3_u2")

    # 1. Live Arena telemetry
    room = client.post("/api/v1/arena/rooms", json={"title": "Batch3 Arena"})
    assert room.status_code == 200
    code = room.json()["code"]
    assert client.post(f"/api/v1/arena/rooms/{code}/rematch", headers=h1).status_code == 200
    evs = client.get(f"/api/v1/arena/rooms/{code}/events")
    assert evs.status_code == 200
    assert len(evs.json()) >= 2

    # 2. Playground starter templates & private snippet
    assert len(client.get("/api/v1/snippets/templates").json()) >= 4
    snip = client.post(
        "/api/v1/snippets",
        json={"title": "B3 Snippet", "language": "python", "code": "print(42)", "is_public": False},
        headers=h1,
    )
    assert snip.status_code == 201
    assert client.patch(f"/api/v1/snippets/{snip.json()['id']}", json={"is_public": True}, headers=h1).status_code == 200

    # 3. Question bank bulk import & stats
    qb = client.post(
        "/api/v1/question-bank/bulk-import",
        json={
            "items": [
                {
                    "category": "quiz",
                    "difficulty": "medium",
                    "topic": "HTTP",
                    "prompt": "Idempotent method?",
                    "question_type": "single",
                    "options": ["POST", "PUT"],
                    "correct_answer": "PUT",
                }
            ]
        },
        headers=h1,
    )
    assert qb.status_code == 201
    assert client.get("/api/v1/question-bank/stats").json()["total"] >= 1

    # 4. Mentorship accept + goals
    assert (
        client.post(
            "/api/v1/mentorship/become-mentor",
            json={"headline": "Batch 3 Mentor", "specialties": ["python"]},
            headers=h2,
        ).status_code
        == 201
    )
    msess = client.post(
        "/api/v1/mentorship/sessions",
        json={"mentor_user_id": u2_id, "topic": "FastAPI"},
        headers=h1,
    )
    assert msess.status_code == 201
    msess_id = msess.json()["id"]
    assert client.post(f"/api/v1/mentorship/sessions/{msess_id}/accept", headers=h2).status_code == 200
    goal = client.post(
        f"/api/v1/mentorship/sessions/{msess_id}/goals",
        json={"title": "Build clean routers"},
        headers=h1,
    )
    assert goal.status_code == 201
    assert (
        client.post(f"/api/v1/mentorship/sessions/{msess_id}/goals/{goal.json()['id']}/toggle", headers=h2).status_code
        == 200
    )

    # 5. Study room task + timer
    sr = client.post(
        "/api/v1/study-rooms",
        json={"title": "B3 Study Room", "topic": "SQL", "max_participants": 5},
        headers=h1,
    )
    assert sr.status_code == 201
    sr_id = sr.json()["id"]
    assert client.post(f"/api/v1/study-rooms/{sr_id}/tasks", json={"title": "Index tuning"}, headers=h1).status_code == 201
    assert (
        client.post(f"/api/v1/study-rooms/{sr_id}/timer", json={"phase": "focus", "duration_minutes": 25}, headers=h1).status_code
        == 200
    )

    # 6. Webhook secret rotation
    wh = client.post(
        "/api/v1/webhooks",
        json={"url": "https://example.org/b3", "events": ["xp.awarded"]},
        headers=h1,
    )
    assert wh.status_code == 201
    assert client.post(f"/api/v1/webhooks/{wh.json()['id']}/rotate-secret", headers=h1).status_code == 200

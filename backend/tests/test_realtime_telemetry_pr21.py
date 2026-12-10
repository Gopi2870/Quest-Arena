def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_arena_room_telemetry_rematch_forfeit_and_matchmaking_history(client):
    h1 = _reg(client, "arena_p1@questarena.dev", "arena_p1")
    h2 = _reg(client, "arena_p2@questarena.dev", "arena_p2")

    # Create room -> records arena.room_created event
    room_res = client.post("/api/v1/arena/rooms", json={"title": "PR21 Telemetry Arena"})
    assert room_res.status_code == 200
    room_code = room_res.json()["code"]

    # Unauthenticated forfeit/rematch blocked
    assert client.post(f"/api/v1/arena/rooms/{room_code}/rematch").status_code == 401
    assert client.post(f"/api/v1/arena/rooms/{room_code}/forfeit").status_code == 401

    # Rematch & forfeit succeed for authenticated player
    rematch = client.post(f"/api/v1/arena/rooms/{room_code}/rematch", headers=h1)
    assert rematch.status_code == 200
    assert rematch.json()["status"] == "reset"
    assert rematch.json()["room"]["status"] == "waiting"

    forfeit = client.post(f"/api/v1/arena/rooms/{room_code}/forfeit", headers=h1)
    assert forfeit.status_code == 200
    assert forfeit.json()["status"] == "forfeited"

    events = client.get(f"/api/v1/arena/rooms/{room_code}/events")
    assert events.status_code == 200
    event_types = [e["event_type"] for e in events.json()]
    assert "arena.room_created" in event_types
    assert "arena.rematch" in event_types
    assert "arena.forfeit" in event_types

    # Matchmaking queue + match + history
    q1 = client.post("/api/v1/matchmaking/queue", json={"category": "coding"}, headers=h1)
    assert q1.status_code == 200
    assert q1.json()["status"] == "queued"

    q2 = client.post("/api/v1/matchmaking/queue", json={"category": "coding"}, headers=h2)
    assert q2.status_code == 200
    assert q2.json()["status"] == "matched"

    hist = client.get("/api/v1/matchmaking/history/my", headers=h1)
    assert hist.status_code == 200
    assert hist.json()["elo"] >= 1000
    assert len(hist.json()["tickets"]) >= 1
    assert hist.json()["tickets"][0]["status"] == "matched"

def test_arena_rooms_and_seed(client):
    rooms = client.get("/api/v1/arena/rooms")
    assert rooms.status_code == 200
    assert len(rooms.json()) >= 2

    created = client.post("/api/v1/arena/rooms", json={"title": "Boss Raid"})
    assert created.status_code == 200
    assert created.json()["title"] == "Boss Raid"

    seeded = client.post("/api/v1/arena/seed")
    assert seeded.status_code == 200
    assert seeded.json()["seeded_challenges"] >= 4

    challenges = client.get("/api/v1/challenges")
    assert challenges.status_code == 200
    assert len(challenges.json()) >= 4

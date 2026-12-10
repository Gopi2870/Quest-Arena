from fastapi.testclient import TestClient


def test_arena_room_search_summary_and_stats(client: TestClient):
    blitz = client.get("/api/v1/arena/rooms?q=Blitz")
    assert blitz.status_code == 200
    assert any(r["code"] == "BLITZ-1" for r in blitz.json())

    created = client.post("/api/v1/arena/rooms", json={"title": "PR71 Tactical Duel"})
    assert created.status_code == 200
    code = created.json()["code"]

    summary = client.get(f"/api/v1/arena/rooms/{code}/summary")
    assert summary.status_code == 200
    s = summary.json()
    assert s["code"] == code
    assert s["title"] == "PR71 Tactical Duel"
    assert s["total_events"] >= 1

    assert client.get("/api/v1/arena/rooms/NOPE-999/summary").status_code == 404

    stats = client.get("/api/v1/arena/stats")
    assert stats.status_code == 200
    st = stats.json()
    assert st["total_rooms"] >= 3
    assert st["total_recorded_events"] >= 1

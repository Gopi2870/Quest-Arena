def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_study_room_tasks_pomodoro_timer_and_host_close(client):
    h_host = _reg(client, "sr_host@questarena.dev", "sr_host")
    h_mem = _reg(client, "sr_mem@questarena.dev", "sr_mem")
    h_late = _reg(client, "sr_late@questarena.dev", "sr_late")

    room = client.post(
        "/api/v1/study-rooms",
        json={"title": "Graphs Sprint Room", "topic": "Graphs", "max_participants": 10},
        headers=h_host,
    )
    assert room.status_code == 201
    room_id = room.json()["id"]
    invite_code = room.json()["invite_code"]

    # Non-member blocked from tasks and timer
    assert client.get(f"/api/v1/study-rooms/{room_id}/tasks", headers=h_mem).status_code == 403
    assert client.get(f"/api/v1/study-rooms/{room_id}/timer", headers=h_mem).status_code == 403

    # Member joins
    assert client.post("/api/v1/study-rooms/join", json={"invite_code": invite_code}, headers=h_mem).status_code == 200

    # Member adds & toggles task
    task = client.post(
        f"/api/v1/study-rooms/{room_id}/tasks",
        json={"title": "Review Bellman-Ford edge relaxation"},
        headers=h_mem,
    )
    assert task.status_code == 201
    task_id = task.json()["id"]

    toggled = client.post(f"/api/v1/study-rooms/{room_id}/tasks/{task_id}/toggle", headers=h_host)
    assert toggled.status_code == 200
    assert toggled.json()["completed"] is True

    # Non-host cannot control timer or close room
    assert (
        client.post(
            f"/api/v1/study-rooms/{room_id}/timer",
            json={"phase": "break", "duration_minutes": 5},
            headers=h_mem,
        ).status_code
        == 403
    )
    assert client.post(f"/api/v1/study-rooms/{room_id}/close", headers=h_mem).status_code == 403

    # Host sets timer and closes room
    timer = client.post(
        f"/api/v1/study-rooms/{room_id}/timer",
        json={"phase": "break", "duration_minutes": 5},
        headers=h_host,
    )
    assert timer.status_code == 200
    assert timer.json()["phase"] == "break"

    closed = client.post(f"/api/v1/study-rooms/{room_id}/close", headers=h_host)
    assert closed.status_code == 200
    assert closed.json()["is_active"] is False

    # Late join blocked
    assert (
        client.post("/api/v1/study-rooms/join", json={"invite_code": invite_code}, headers=h_late).status_code
        == 404
    )

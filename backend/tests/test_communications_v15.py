from datetime import UTC, datetime, timedelta


def test_direct_messaging_and_reminder_dispatch(client):
    u1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "comm_a_v15@questarena.dev",
            "username": "commav15",
            "password": "Password123!",
            "full_name": "Comm A",
        },
    )
    u2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "comm_b_v15@questarena.dev",
            "username": "commbv15",
            "password": "Password123!",
            "full_name": "Comm B",
        },
    )
    h1 = {"Authorization": f"Bearer {u1.json()['tokens']['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2.json()['tokens']['access_token']}"}

    sent = client.post(
        "/api/v1/communications/messages",
        json={"recipient_username": "commbv15", "subject": "Squad Match", "body": "Ready at 18:00 UTC?"},
        headers=h1,
    )
    assert sent.status_code == 201
    msg_id = sent.json()["id"]

    inbox = client.get("/api/v1/communications/messages/inbox", headers=h2)
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1
    assert inbox.json()[0]["sender_username"] == "commav15"

    # Sender cannot mark recipient's message read
    assert client.post(f"/api/v1/communications/messages/{msg_id}/read", headers=h1).status_code == 403
    assert client.post(f"/api/v1/communications/messages/{msg_id}/read", headers=h2).status_code == 200

    # Schedule due reminder and dispatch
    past_due = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
    rem = client.post(
        "/api/v1/communications/reminders",
        json={
            "reminder_type": "tournament",
            "reference_id": 10,
            "title": "Finals Kickoff",
            "remind_at": past_due,
        },
        headers=h2,
    )
    assert rem.status_code == 201

    disp = client.post("/api/v1/communications/reminders/dispatch", headers=h2)
    assert disp.status_code == 200
    assert disp.json()["dispatched_count"] == 1

    notifs = client.get("/api/v1/notifications", headers=h2)
    assert notifs.status_code == 200
    assert any("Finals Kickoff" in n["title"] for n in notifs.json()["items"])

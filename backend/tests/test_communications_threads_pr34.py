from datetime import UTC, datetime, timedelta


def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_direct_message_threads_sent_box_and_reminder_delete(client):
    h_alice = _reg(client, "alice_pr34@questarena.dev", "alice_pr34")
    h_bob = _reg(client, "bob_pr34@questarena.dev", "bob_pr34")

    # Alice sends two messages to Bob; Bob replies once
    m1 = client.post(
        "/api/v1/communications/messages",
        json={"recipient_username": "bob_pr34", "subject": "Teamup", "body": "Ready for round 1?"},
        headers=h_alice,
    )
    assert m1.status_code == 201
    m2 = client.post(
        "/api/v1/communications/messages",
        json={"recipient_username": "alice_pr34", "subject": "Re: Teamup", "body": "Yes, let's go!"},
        headers=h_bob,
    )
    assert m2.status_code == 201

    sent = client.get("/api/v1/communications/messages/sent", headers=h_alice)
    assert sent.status_code == 200
    assert len(sent.json()) == 1
    assert sent.json()[0]["recipient_username"] == "bob_pr34"

    convs_bob = client.get("/api/v1/communications/conversations", headers=h_bob)
    assert convs_bob.status_code == 200
    assert len(convs_bob.json()) == 1
    assert convs_bob.json()[0]["peer_username"] == "alice_pr34"
    assert convs_bob.json()[0]["unread_count"] == 1

    thread = client.get("/api/v1/communications/conversations/bob_pr34", headers=h_alice)
    assert thread.status_code == 200
    assert len(thread.json()) == 2
    assert thread.json()[0]["body"] == "Ready for round 1?"
    assert thread.json()[1]["body"] == "Yes, let's go!"

    # Reminder owner-guarded delete
    rem = client.post(
        "/api/v1/communications/reminders",
        json={
            "reminder_type": "tournament",
            "reference_id": 10,
            "title": "Finals",
            "remind_at": (datetime.now(UTC) + timedelta(hours=2)).isoformat(),
        },
        headers=h_alice,
    )
    assert rem.status_code == 201
    rem_id = rem.json()["id"]

    assert client.delete(f"/api/v1/communications/reminders/{rem_id}", headers=h_bob).status_code == 404
    assert client.delete(f"/api/v1/communications/reminders/{rem_id}", headers=h_alice).status_code == 204

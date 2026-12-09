from app.models.user import User
from app.services.achievement_rules import evaluate_extended_badges


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_study_rooms_notes_and_extended_badges(client, db_session):
    uid, h1 = _reg(client, "sr1@questarena.dev", "sr_host")
    _, h2 = _reg(client, "sr2@questarena.dev", "sr_peer")

    room = client.post(
        "/api/v1/study-rooms",
        json={"title": "Dynamic Programming Prep", "topic": "Algorithms"},
        headers=h1,
    )
    assert room.status_code == 201
    rid = room.json()["id"]
    code = room.json()["invite_code"]

    # Non-member cannot read notes
    assert client.get(f"/api/v1/study-rooms/{rid}/notes", headers=h2).status_code == 403

    # Join and share note
    assert client.post("/api/v1/study-rooms/join", json={"invite_code": code}, headers=h2).status_code == 200
    note = client.post(
        f"/api/v1/study-rooms/{rid}/notes",
        json={"title": "Memoization Pattern", "content": "Use @lru_cache or dp[] table."},
        headers=h2,
    )
    assert note.status_code == 201
    assert len(client.get(f"/api/v1/study-rooms/{rid}/notes", headers=h1).json()) == 1

    # Extended badges evaluation
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Badge Coding",
            "description": "Print ok to stdout.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "ok"}]},
        },
        headers=h1,
    ).json()
    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print('ok')"}},
        headers=h1,
    )
    user = db_session.get(User, uid)
    user.streak_days = 4
    db_session.commit()
    unlocked = evaluate_extended_badges(db_session, user)
    assert "coding_novice" in unlocked
    assert "streak_warrior" in unlocked

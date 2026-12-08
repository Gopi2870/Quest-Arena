def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_xp_award_idempotency_badges_and_leaderboard(client):
    h1 = _reg(client, "champ@questarena.dev", "champ")
    h2 = _reg(client, "runner@questarena.dev", "runner")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "XP Quiz",
            "description": "Answer 1 question for 600 XP.",
            "category": "quiz",
            "xp_reward": 600,
            "config": {
                "questions": [
                    {"id": "q1", "type": "single", "prompt": "2+2?", "options": ["3", "4"], "correct_answer": "4"}
                ]
            },
        },
        headers=h1,
    ).json()

    # Pass twice — XP must only be awarded once!
    s1 = client.post(f"/api/v1/challenges/{ch['id']}/submissions", json={"payload": {"answers": {"q1": "4"}}}, headers=h1)
    s2 = client.post(f"/api/v1/challenges/{ch['id']}/submissions", json={"payload": {"answers": {"q1": "4"}}}, headers=h1)
    assert s1.status_code == 201
    assert s2.status_code == 201

    me = client.get("/api/v1/auth/me", headers=h1).json()
    assert me["xp"] == 600
    assert me["level"] == 2  # 1 + (600 // 500)

    history = client.get("/api/v1/gamification/me/xp-history", headers=h1).json()
    assert len(history) == 1

    badges = client.get("/api/v1/gamification/badges", headers=h1).json()
    unlocked_codes = {b["code"] for b in badges if b["unlocked"]}
    assert "first_victory" in unlocked_codes
    assert "rising_star" in unlocked_codes

    lb = client.get("/api/v1/gamification/leaderboard").json()
    assert len(lb) == 2
    assert lb[0]["username"] == "champ"
    assert lb[0]["rank"] == 1
    assert lb[1]["username"] == "runner"
    assert lb[1]["xp"] == 0

from app.core.security import create_access_token
from app.models.user import User, UserRole


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_seasons_standings_and_editorial_solutions(client, db_session):
    uid, h = _reg(client, "sea@questarena.dev", "season_pro")
    user = db_session.get(User, uid)
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}

    s = client.post("/api/v1/seasons", json={"name": "Season 1 Ignition", "xp_multiplier": 2.0}, headers=admin_h)
    assert s.status_code == 201
    sid = s.json()["id"]

    rec = client.post(f"/api/v1/seasons/{sid}/record-xp", json={"xp_earned": 400, "won": True}, headers=h)
    assert rec.status_code == 200
    assert rec.json()["season_xp"] == 800
    assert rec.json()["rank_tier"] == "Gold"

    lb = client.get(f"/api/v1/seasons/{sid}/leaderboard").json()
    assert lb[0]["username"] == "season_pro"

    # Shared solution gated by passing
    _, player_h = _reg(client, "solp@questarena.dev", "sol_player")
    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Editorial Coding",
            "description": "Print 7 to stdout.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "7"}]},
        },
        headers=h,
    ).json()

    assert (
        client.post(
            f"/api/v1/solutions/challenge/{ch['id']}",
            json={"title": "My Sol", "code_or_notes": "print(7)"},
            headers=player_h,
        ).status_code
        == 403
    )

    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(7)"}},
        headers=player_h,
    )
    sol = client.post(
        f"/api/v1/solutions/challenge/{ch['id']}",
        json={"title": "O(1) Print", "code_or_notes": "print(7)", "complexity_notes": "O(1) time"},
        headers=player_h,
    )
    assert sol.status_code == 201
    up = client.post(f"/api/v1/solutions/{sol.json()['id']}/upvote", headers=h)
    assert up.json()["upvotes"] == 1

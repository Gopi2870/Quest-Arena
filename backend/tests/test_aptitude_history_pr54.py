def _reg(client, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_aptitude_history_filter_and_leaderboard(client):
    h1 = _reg(client, "apt_u1_pr54@questarena.dev", "apt_u1_pr54")

    for dom in ("numerical", "logical"):
        st = client.post(
            "/api/v1/aptitude/practice/start",
            json={"domain": dom, "difficulty": "medium", "question_count": 2},
            headers=h1,
        )
        assert st.status_code == 201
        sid = st.json()["session_id"]
        ans = {q["id"]: q["options"][0] for q in st.json()["questions"]}
        assert (
            client.post(
                f"/api/v1/aptitude/practice/{sid}/submit",
                json={"answers": ans, "duration_seconds": 25},
                headers=h1,
            ).status_code
            == 200
        )

    all_hist = client.get("/api/v1/aptitude/history/my", headers=h1)
    assert all_hist.status_code == 200
    assert len(all_hist.json()) == 2

    num_hist = client.get("/api/v1/aptitude/history/my?domain=numerical", headers=h1)
    assert num_hist.status_code == 200
    assert len(num_hist.json()) == 1
    assert num_hist.json()[0]["domain"] == "numerical"

    lb = client.get("/api/v1/aptitude/leaderboard")
    assert lb.status_code == 200
    assert any(r["username"] == "apt_u1_pr54" and r["drills_completed"] == 2 for r in lb.json())

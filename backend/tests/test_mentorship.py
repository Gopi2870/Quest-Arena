def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_peer_mentorship_lifecycle_and_xp_bounty(client):
    m_id, mentor_h = _reg(client, "mentor@questarena.dev", "senior_mentor")
    _, mentee_h = _reg(client, "mentee@questarena.dev", "junior_mentee")

    mp = client.post(
        "/api/v1/mentorship/become-mentor",
        json={"headline": "Staff Backend Engineer — Python & SQL", "specialties": ["python", "sql"]},
        headers=mentor_h,
    )
    assert mp.status_code == 201
    assert len(client.get("/api/v1/mentorship/mentors").json()) == 1

    sess = client.post(
        "/api/v1/mentorship/sessions",
        json={"mentor_user_id": m_id, "topic": "Alembic & SQLAlchemy Optimization"},
        headers=mentee_h,
    )
    assert sess.status_code == 201
    sid = sess.json()["id"]

    done = client.post(f"/api/v1/mentorship/sessions/{sid}/complete", headers=mentee_h)
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    mentor_me = client.get("/api/v1/auth/me", headers=mentor_h).json()
    assert mentor_me["xp"] == 100

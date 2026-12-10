def test_user_api_key_scopes_password_change_and_security_activity(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "sec_pr39@questarena.dev", "username": "sec_pr39", "password": "Password123"},
    )
    assert reg.status_code == 201
    h = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # Invalid scope rejected (400)
    bad_key = client.post(
        "/api/v1/users/me/api-keys",
        json={"name": "Bad Key", "scopes": ["superadmin"]},
        headers=h,
    )
    assert bad_key.status_code == 400

    # Valid scope succeeds
    good_key = client.post(
        "/api/v1/users/me/api-keys",
        json={"name": "Analytics Reader", "scopes": ["read", "analytics"]},
        headers=h,
    )
    assert good_key.status_code == 201
    assert good_key.json()["raw_key"].startswith("qa_live_")

    # Same password rejected (400)
    same_pw = client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "Password123", "new_password": "Password123"},
        headers=h,
    )
    assert same_pw.status_code == 400

    # New password succeeds and revokes active sessions
    chg = client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "Password123", "new_password": "NewPassword456"},
        headers=h,
    )
    assert chg.status_code == 200

    act = client.get("/api/v1/users/me/security-activity", headers=h)
    assert act.status_code == 200
    data = act.json()
    assert data["active_sessions"] == 0
    assert data["active_api_keys"] == 1
    actions = {e["action"] for e in data["events"]}
    assert "api_key.create" in actions
    assert "auth.password_changed" in actions

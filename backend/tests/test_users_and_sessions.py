from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_sessions_api_keys_password_change_and_public_profile(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sec@questarena.dev",
            "username": "sec_player",
            "password": "OldPassword123",
            "full_name": "Security Player",
        },
    ).json()
    h = {"Authorization": f"Bearer {reg['tokens']['access_token']}"}

    # Sessions tracked on register
    sessions = client.get("/api/v1/users/me/sessions", headers=h)
    assert sessions.status_code == 200
    assert len(sessions.json()) == 1
    sid = sessions.json()[0]["id"]

    # Revoke session
    rev = client.post(f"/api/v1/users/me/sessions/{sid}/revoke", headers=h)
    assert rev.status_code == 200
    assert rev.json()["is_revoked"] is True

    # Create & list & revoke API key
    key_res = client.post(
        "/api/v1/users/me/api-keys",
        json={"name": "CI Runner", "scopes": ["read", "submit"]},
        headers=h,
    )
    assert key_res.status_code == 201
    assert key_res.json()["raw_key"].startswith("qa_live_")
    kid = key_res.json()["id"]

    keys = client.get("/api/v1/users/me/api-keys", headers=h).json()
    assert len(keys) == 1

    del_res = client.delete(f"/api/v1/users/me/api-keys/{kid}", headers=h)
    assert del_res.status_code == 204
    assert len(client.get("/api/v1/users/me/api-keys", headers=h).json()) == 0

    # Change password
    pw = client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "OldPassword123", "new_password": "NewPassword456"},
        headers=h,
    )
    assert pw.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "sec@questarena.dev", "password": "NewPassword456"},
        ).status_code
        == 200
    )

    # Public profile
    pub = client.get("/api/v1/users/sec_player")
    assert pub.status_code == 200
    assert pub.json()["full_name"] == "Security Player"

    # Admin role update
    user = db_session.get(User, reg["user"]["id"])
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}
    role_upd = client.patch(f"/api/v1/users/{user.id}/role", json={"role": "reviewer"}, headers=admin_h)
    assert role_upd.status_code == 200
    assert role_upd.json()["role"] == "reviewer"

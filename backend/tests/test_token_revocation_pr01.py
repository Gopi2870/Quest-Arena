def test_logout_revokes_access_token(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "revoke_pr01@questarena.dev",
            "username": "revoke_pr01",
            "full_name": "Revoke User",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]

    me_ok = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_ok.status_code == 200

    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout.status_code == 200
    assert logout.json()["ok"] is True

    me_revoked = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_revoked.status_code == 401
    assert "revoked" in me_revoked.json()["detail"].lower()

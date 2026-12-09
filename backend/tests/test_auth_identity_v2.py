from app.api.v1.auth_identity import compute_totp


def test_email_verification_and_login_history(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "identity_v2@questarena.dev",
            "username": "identityv2",
            "password": "Password123!",
            "full_name": "Identity V2",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["tokens"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    req = client.post("/api/v1/auth/verify-email/request", headers=headers)
    assert req.status_code == 200
    assert req.json()["already_verified"] is False
    ver_token = req.json()["verification_token"]

    confirm = client.post("/api/v1/auth/verify-email/confirm", json={"token": ver_token})
    assert confirm.status_code == 200
    assert confirm.json()["email_verified"] is True

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email_verified"] is True

    # Trigger failed and successful logins to populate login history
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "identity_v2@questarena.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "identity_v2@questarena.dev", "password": "Password123!"},
    )
    assert good_login.status_code == 200

    history = client.get("/api/v1/auth/login-history", headers=headers)
    assert history.status_code == 200
    statuses = [row["status"] for row in history.json()]
    assert "success" in statuses
    assert "failed" in statuses


def test_password_reset_and_mfa_lifecycle(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "mfa_reset@questarena.dev",
            "username": "mfareset",
            "password": "Password123!",
            "full_name": "MFA Reset User",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    # MFA setup + enable with valid TOTP + disable
    setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    assert len(setup.json()["backup_codes"]) == 6

    totp = compute_totp(secret)
    enable = client.post("/api/v1/auth/mfa/enable", json={"code": totp}, headers=headers)
    assert enable.status_code == 200
    assert enable.json()["is_enabled"] is True

    status_res = client.get("/api/v1/auth/mfa/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["is_enabled"] is True

    disable = client.post("/api/v1/auth/mfa/disable", json={"password": "Password123!"}, headers=headers)
    assert disable.status_code == 200
    assert disable.json()["is_enabled"] is False

    # Password reset flow
    reset_req = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "mfa_reset@questarena.dev"},
    )
    assert reset_req.status_code == 200
    reset_token = reset_req.json()["reset_token"]

    reset_confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "NewPassword456!"},
    )
    assert reset_confirm.status_code == 200
    assert reset_confirm.json()["sessions_revoked"] is True

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "mfa_reset@questarena.dev", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200

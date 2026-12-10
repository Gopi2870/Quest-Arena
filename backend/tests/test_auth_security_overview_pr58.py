from fastapi.testclient import TestClient

from app.api.v1.auth_identity import compute_totp


def test_login_history_filter_and_security_overview(client: TestClient):
    assert client.get("/api/v1/auth/login-history").status_code == 401
    assert client.get("/api/v1/auth/security-overview").status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "secuser@example.com",
            "username": "secuser",
            "password": "Password123!",
            "full_name": "Security User",
        },
    )
    assert reg.status_code == 201

    # Failed login attempt
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "secuser@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Successful login attempt
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "secuser@example.com", "password": "Password123!"},
    )
    assert good_login.status_code == 200
    headers = {"Authorization": f"Bearer {good_login.json()['tokens']['access_token']}"}

    all_history = client.get("/api/v1/auth/login-history", headers=headers)
    assert all_history.status_code == 200
    statuses = {item["status"] for item in all_history.json()}
    assert statuses == {"failed", "success"}

    success_only = client.get("/api/v1/auth/login-history?success_only=true", headers=headers)
    assert success_only.status_code == 200
    success_items = success_only.json()
    assert len(success_items) >= 1
    assert all(item["status"] == "success" for item in success_items)

    overview = client.get("/api/v1/auth/security-overview", headers=headers)
    assert overview.status_code == 200
    data = overview.json()
    assert data["email_verified"] is False
    assert data["mfa_enabled"] is False
    assert data["active_sessions_count"] >= 1
    assert data["recent_failed_logins"] == 1
    assert data["last_login_at"] is not None

    # Enable MFA and confirm security-overview reflects it
    mfa_setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert mfa_setup.status_code == 200
    secret = mfa_setup.json()["secret"]
    enable_resp = client.post(
        "/api/v1/auth/mfa/enable",
        json={"code": compute_totp(secret)},
        headers=headers,
    )
    assert enable_resp.status_code == 200

    overview_after = client.get("/api/v1/auth/security-overview", headers=headers)
    assert overview_after.status_code == 200
    assert overview_after.json()["mfa_enabled"] is True

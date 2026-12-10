from fastapi.testclient import TestClient

from app.api.v1.auth_identity import compute_totp


def test_security_my_checklist_score_progression(client: TestClient):
    assert client.get("/api/v1/security/v2/my-checklist").status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "chk_pr97@questarena.dev",
            "username": "chk_pr97",
            "password": "Password123!",
            "full_name": "Checklist PR97",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['tokens']['access_token']}"}

    before = client.get("/api/v1/security/v2/my-checklist", headers=headers)
    assert before.status_code == 200
    b = before.json()
    assert b["score"] == 50
    assert b["email_verified"] is False
    assert b["mfa_enabled"] is False
    assert len(b["recommendations"]) == 2

    # Verify email
    ev_req = client.post("/api/v1/auth/verify-email/request", headers=headers)
    assert ev_req.status_code == 200
    token = ev_req.json()["verification_token"]
    assert client.post("/api/v1/auth/verify-email/confirm", json={"token": token}, headers=headers).status_code == 200

    # Enable MFA
    mfa_setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert mfa_setup.status_code == 200
    code = compute_totp(mfa_setup.json()["secret"])
    assert client.post("/api/v1/auth/mfa/enable", json={"code": code}, headers=headers).status_code == 200

    after = client.get("/api/v1/security/v2/my-checklist", headers=headers)
    assert after.status_code == 200
    a = after.json()
    assert a["score"] == 100
    assert a["email_verified"] is True
    assert a["mfa_enabled"] is True
    assert a["recommendations"] == []

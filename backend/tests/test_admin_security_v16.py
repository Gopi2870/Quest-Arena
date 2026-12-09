from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.organization import Organization
from app.models.user import User, UserRole


def test_admin_security_events_moderation_and_operational_health(client, db_session):
    u_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user_v16@questarena.dev",
            "username": "userv16",
            "password": "Password123!",
            "full_name": "User V16",
        },
    )
    a_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin_v16@questarena.dev",
            "username": "adminv16",
            "password": "Password123!",
            "full_name": "Admin V16",
        },
    )
    u_id = u_reg.json()["user"]["id"]
    a_id = a_reg.json()["user"]["id"]
    h_user = {"Authorization": f"Bearer {u_reg.json()['tokens']['access_token']}"}

    # Promote admin_v16 to ADMIN in DB and re-login to get admin JWT
    admin_obj = db_session.get(User, a_id)
    admin_obj.role = UserRole.ADMIN
    db_session.add(admin_obj)
    ch = Challenge(
        title="Moderation Target",
        slug="mod-target-v16",
        description="Test moderation",
        category=ChallengeCategory.QUIZ,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u_id,
    )
    org = Organization(name="Verify Org V16", slug="verify-org-v16", invite_code="V16ORG", owner_id=u_id, is_verified=False)
    db_session.add_all([ch, org])
    db_session.commit()

    a_login = client.post("/api/v1/auth/login", json={"email": "admin_v16@questarena.dev", "password": "Password123!"})
    h_admin = {"Authorization": f"Bearer {a_login.json()['tokens']['access_token']}"}

    # Non-admin blocked
    assert client.get("/api/v1/admin/security/events", headers=h_user).status_code == 403
    assert client.get("/api/v1/admin/health/operational", headers=h_user).status_code == 403

    # Trigger 3 failed logins to test abuse alert
    for _ in range(3):
        client.post("/api/v1/auth/login", json={"email": "user_v16@questarena.dev", "password": "WrongPassword!"})

    sec = client.get("/api/v1/admin/security/events", headers=h_admin)
    assert sec.status_code == 200
    assert any(a["email"] == "user_v16@questarena.dev" for a in sec.json()["abuse_alerts"])

    # Moderation actions
    arch = client.post(f"/api/v1/admin/moderation/challenges/{ch.id}/archive", headers=h_admin)
    assert arch.status_code == 200
    assert arch.json()["status"] == "archived"

    ver = client.post(
        f"/api/v1/admin/moderation/organizations/{org.id}/verify",
        json={"is_verified": True},
        headers=h_admin,
    )
    assert ver.status_code == 200
    assert ver.json()["is_verified"] is True

    role_res = client.post(
        f"/api/v1/admin/moderation/users/{u_id}/role",
        json={"role": "reviewer"},
        headers=h_admin,
    )
    assert role_res.status_code == 200
    assert role_res.json()["role"] == "reviewer"

    op = client.get("/api/v1/admin/health/operational", headers=h_admin)
    assert op.status_code == 200
    assert op.json()["status"] == "healthy"
    assert op.json()["database_connected"] is True

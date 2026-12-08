from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_refresh_and_profile(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@questarena.dev",
            "username": "alice_q",
            "password": "StrongPassword123",
            "full_name": "Alice Quest",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "alice@questarena.dev"
    assert data["user"]["role"] == "user"
    access_token = data["tokens"]["access_token"]
    refresh_token = data["tokens"]["refresh_token"]

    # Duplicate email or username fails
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@questarena.dev",
            "username": "alice_other",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409

    # Login
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@questarena.dev", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["username"] == "alice_q"

    # Me
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Quest"

    # Update profile
    upd = client.patch(
        "/api/v1/auth/me",
        json={"bio": "Competitive coder"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert upd.status_code == 200
    assert upd.json()["bio"] == "Competitive coder"

    # Refresh token
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref.status_code == 200
    assert "access_token" in ref.json()


def test_rbac_admin_only_users_list(client, db_session):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@questarena.dev", "username": "bob_q", "password": "Password123"},
    )
    user_token = reg.json()["tokens"]["access_token"]

    forbidden = client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {user_token}"})
    assert forbidden.status_code == 403

    user = db_session.get(User, reg.json()["user"]["id"])
    user.role = UserRole.ADMIN
    db_session.commit()

    admin_token = create_access_token(user.id, UserRole.ADMIN.value)
    ok = client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert ok.status_code == 200
    assert len(ok.json()) == 1

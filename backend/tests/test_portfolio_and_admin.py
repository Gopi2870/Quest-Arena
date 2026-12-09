from app.core.security import create_access_token
from app.models.user import User, UserRole


def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return res.json()["user"]["id"], {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_certificates_portfolio_and_admin_console(client, db_session):
    uid, h = _reg(client, "cert@questarena.dev", "cert_user")

    ch = client.post(
        "/api/v1/challenges",
        json={
            "title": "Cert Coding Challenge",
            "description": "Print 42 to standard output.",
            "category": "coding",
            "config": {"test_cases": [{"input": "", "expected_output": "42"}]},
        },
        headers=h,
    ).json()

    # Cannot issue before passing
    assert client.post(f"/api/v1/portfolio/certificates/issue/{ch['id']}", headers=h).status_code == 400

    # Pass challenge
    client.post(
        f"/api/v1/challenges/{ch['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(42)"}},
        headers=h,
    )

    cert = client.post(f"/api/v1/portfolio/certificates/issue/{ch['id']}", headers=h)
    assert cert.status_code == 201
    code = cert.json()["verification_code"]

    # Public verification
    ver = client.get(f"/api/v1/portfolio/certificates/verify/{code}")
    assert ver.status_code == 200
    assert ver.json()["valid"] is True
    assert ver.json()["recipient_username"] == "cert_user"

    # Portfolio
    port = client.get("/api/v1/portfolio/me", headers=h).json()
    assert len(port["certificates"]) == 1
    assert len(port["badges"]) >= 1

    # Admin metrics & feature flags
    assert client.get("/api/v1/admin/metrics", headers=h).status_code == 403

    user = db_session.get(User, uid)
    user.role = UserRole.ADMIN
    db_session.commit()
    admin_h = {"Authorization": f"Bearer {create_access_token(user.id, UserRole.ADMIN.value)}"}

    metrics = client.get("/api/v1/admin/metrics", headers=admin_h)
    assert metrics.status_code == 200
    assert metrics.json()["users_count"] == 1

    flag = client.put(
        "/api/v1/admin/feature-flags/live_arena_v2",
        json={"enabled": True, "description": "Enable live multiplayer blitz"},
        headers=admin_h,
    )
    assert flag.status_code == 200
    assert flag.json()["enabled"] is True

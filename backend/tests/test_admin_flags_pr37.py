from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_admin_feature_flags_role_updates_and_audit_csv(client, db_session: Session):
    admin = User(
        email="adm_pr37@questarena.dev",
        username="adm_pr37",
        full_name="Admin PR37",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    member = User(
        email="mem_pr37@questarena.dev",
        username="mem_pr37",
        full_name="Member PR37",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, member])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(member)

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_mem = {"Authorization": f"Bearer {create_access_token(member.id, member.role.value)}"}

    # Feature flag upsert -> check -> delete (non-admin blocked)
    assert client.put("/api/v1/admin/feature-flags/live_duels_v2", json={"enabled": True}, headers=h_mem).status_code == 403
    up = client.put(
        "/api/v1/admin/feature-flags/live_duels_v2",
        json={"enabled": True, "description": "Enable v2 duels"},
        headers=h_admin,
    )
    assert up.status_code == 200
    assert client.get("/api/v1/admin/feature-flags/live_duels_v2/check").json()["enabled"] is True

    # Self-demotion blocked (400); promote member to reviewer (200)
    assert (
        client.post(f"/api/v1/admin/users/{admin.id}/role", json={"role": "user"}, headers=h_admin).status_code == 400
    )
    assert (
        client.post(f"/api/v1/admin/users/{member.id}/role", json={"role": "reviewer"}, headers=h_mem).status_code
        == 403
    )
    prom = client.post(f"/api/v1/admin/users/{member.id}/role", json={"role": "reviewer"}, headers=h_admin)
    assert prom.status_code == 200
    assert prom.json()["role"] == "reviewer"

    # Delete feature flag -> check returns False
    assert client.delete("/api/v1/admin/feature-flags/live_duels_v2", headers=h_admin).status_code == 204
    assert client.get("/api/v1/admin/feature-flags/live_duels_v2/check").json()["enabled"] is False

    # Audit CSV export
    assert client.get("/api/v1/admin/audit-logs/export", headers=h_mem).status_code == 403
    csv_res = client.get("/api/v1/admin/audit-logs/export", headers=h_admin)
    assert csv_res.status_code == 200
    assert "platform.user_role_updated" in csv_res.text

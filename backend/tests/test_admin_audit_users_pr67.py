from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_admin_audit_log_filters_and_users_summary(client: TestClient, db_session: Session):
    assert client.get("/api/v1/admin/audit-logs").status_code == 401
    assert client.get("/api/v1/admin/users/summary").status_code == 401

    admin = User(
        email="adm_pr67@questarena.dev",
        username="adm_pr67",
        full_name="Admin PR67",
        hashed_password="h",
        role=UserRole.ADMIN,
        is_active=True,
        email_verified=True,
    )
    regular = User(
        email="reg_pr67@questarena.dev",
        username="reg_pr67",
        full_name="Regular PR67",
        hashed_password="h",
        role=UserRole.USER,
        is_active=True,
        email_verified=False,
    )
    inactive = User(
        email="inact_pr67@questarena.dev",
        username="inact_pr67",
        full_name="Inactive PR67",
        hashed_password="h",
        role=UserRole.USER,
        is_active=False,
        email_verified=False,
    )
    db_session.add_all([admin, regular, inactive])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(regular)

    h_reg = {"Authorization": f"Bearer {create_access_token(str(regular.id), role=regular.role.value)}"}
    assert client.get("/api/v1/admin/audit-logs", headers=h_reg).status_code == 403
    assert client.get("/api/v1/admin/users/summary", headers=h_reg).status_code == 403

    h_adm = {"Authorization": f"Bearer {create_access_token(str(admin.id), role=admin.role.value)}"}
    flag_resp = client.put(
        "/api/v1/admin/feature-flags/dark_arena",
        json={"enabled": True, "description": "Enable dark arena"},
        headers=h_adm,
    )
    assert flag_resp.status_code == 200

    logs_resp = client.get(
        f"/api/v1/admin/audit-logs?action_prefix=platform.feature_flag&user_id={admin.id}",
        headers=h_adm,
    )
    assert logs_resp.status_code == 200
    payload = logs_resp.json()
    assert payload["total"] >= 1
    assert any(item["resource_id"] == "dark_arena" for item in payload["items"])

    summary_resp = client.get("/api/v1/admin/users/summary", headers=h_adm)
    assert summary_resp.status_code == 200
    s = summary_resp.json()
    assert s["total_users"] == 3
    assert s["active_users"] == 2
    assert s["inactive_users"] == 1
    assert s["verified_users"] == 1
    assert s["by_role"]["admin"] == 1
    assert s["by_role"]["user"] == 2

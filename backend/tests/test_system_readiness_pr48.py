from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_system_readiness_version_and_admin_diagnostics(client, db_session: Session):
    admin = User(
        email="sys_adm_pr48@questarena.dev",
        username="sys_adm_pr48",
        full_name="Sys Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    user = User(
        email="sys_usr_pr48@questarena.dev",
        username="sys_usr_pr48",
        full_name="Sys User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, user])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(user)

    ready = client.get("/api/v1/system/health/ready")
    assert ready.status_code == 200
    assert ready.json()["checks"]["database"] == "ok"
    assert isinstance(ready.json()["checks"]["db_latency_ms"], float)

    ver = client.get("/api/v1/system/version")
    assert ver.status_code == 200
    assert ver.json()["app"] == "QuestArena"
    assert ver.json()["db_dialect"] == "sqlite"

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_user = {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}

    assert client.get("/api/v1/system/diagnostics", headers=h_user).status_code == 403
    diag = client.get("/api/v1/system/diagnostics", headers=h_admin)
    assert diag.status_code == 200
    assert diag.json()["users_count"] >= 2

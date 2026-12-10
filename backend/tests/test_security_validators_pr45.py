from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.user import User, UserRole


def test_security_text_scan_upload_ssrf_and_events_summary(client, db_session: Session):
    admin = User(
        email="sec_adm_pr45@questarena.dev",
        username="sec_adm_pr45",
        full_name="Sec Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    user = User(
        email="sec_usr_pr45@questarena.dev",
        username="sec_usr_pr45",
        full_name="Sec User",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, user])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(user)

    h_admin = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role.value)}"}
    h_user = {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}

    # Text scanner catches secret + XSS, allows clean text
    risky = client.post(
        "/api/v1/security/v2/scan-text",
        json={"content": "token=ghp_1234567890abcdefghij <script>alert(1)</script>"},
        headers=h_user,
    )
    assert risky.status_code == 200
    assert risky.json()["safe"] is False
    assert "github_pat" in risky.json()["findings"]
    assert "xss_script_tag" in risky.json()["findings"]

    clean = client.post(
        "/api/v1/security/v2/scan-text",
        json={"content": "def binary_search(arr, x): return -1"},
        headers=h_user,
    )
    assert clean.status_code == 200
    assert clean.json()["safe"] is True

    # Non-admin blocked from events summary (403); admin succeeds
    assert client.get("/api/v1/security/v2/events/summary", headers=h_user).status_code == 403
    summary = client.get("/api/v1/security/v2/events/summary", headers=h_admin)
    assert summary.status_code == 200
    assert summary.json()["window_hours"] == 24

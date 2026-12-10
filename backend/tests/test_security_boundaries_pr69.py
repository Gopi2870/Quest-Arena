from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.billing_v14 import PaidEvent
from app.models.challenge import Challenge, ChallengeCategory, ChallengeDifficulty, ChallengeStatus
from app.models.tournament import Team, TeamMember
from app.models.user import User, UserRole


def test_cross_tenant_and_role_authorization_boundaries(client: TestClient, db_session: Session):
    u1 = User(
        email="sec1_pr69@questarena.dev",
        username="sec1_pr69",
        full_name="Sec One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="sec2_pr69@questarena.dev",
        username="sec2_pr69",
        full_name="Sec Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    # 1. Cross-organization cohort isolation
    org2 = client.post(
        "/api/v1/organizations",
        json={"name": "Org Two PR69", "description": "Org Two"},
        headers=h2,
    ).json()
    cohort2 = client.post(
        f"/api/v1/organizations/{org2['id']}/cohorts",
        json={"name": "Cohort Two", "description": "Restricted"},
        headers=h2,
    ).json()

    assert client.get(f"/api/v1/organizations/{org2['id']}/cohorts/{cohort2['id']}/members", headers=h1).status_code == 403

    # 2. Paid event host isolation
    ev2 = PaidEvent(host_user_id=u2.id, title="Private Event PR69", ticket_price_cents=1500, capacity=20)
    db_session.add(ev2)
    db_session.commit()
    db_session.refresh(ev2)
    assert client.get(f"/api/v1/billing/paid-events/{ev2.id}/tickets", headers=h1).status_code == 403

    # 3. Challenge participant CSV export isolation
    ch2 = Challenge(
        title="Org2 Challenge PR69",
        slug="org2-challenge-pr69",
        description="Challenge",
        category=ChallengeCategory.CODING,
        difficulty=ChallengeDifficulty.EASY,
        status=ChallengeStatus.PUBLISHED,
        creator_id=u2.id,
    )
    db_session.add(ch2)
    db_session.commit()
    db_session.refresh(ch2)
    assert client.get(f"/api/v1/challenges/{ch2.id}/participants/export", headers=h1).status_code == 403

    # 4. Team member removal isolation (non-captain cannot remove another user)
    team2 = Team(name="Team Two PR69", invite_code="T269", captain_id=u2.id)
    db_session.add(team2)
    db_session.commit()
    db_session.refresh(team2)
    db_session.add_all([TeamMember(team_id=team2.id, user_id=u2.id), TeamMember(team_id=team2.id, user_id=u1.id)])
    db_session.commit()
    assert client.delete(f"/api/v1/teams/{team2.id}/members/{u2.id}", headers=h1).status_code == 403
    assert client.delete(f"/api/v1/teams/{team2.id}/members/{u1.id}", headers=h2).status_code == 200

    # 5. Admin endpoints blocked for regular users & security headers present
    resp = client.get("/api/v1/admin/audit-logs", headers=h1)
    assert resp.status_code == 403
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"

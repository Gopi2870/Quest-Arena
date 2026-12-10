from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.organization import Organization, OrganizationMember, OrgMemberRole
from app.models.user import User, UserRole


def test_org_enterprise_features_and_cross_tenant_isolation(client, db_session: Session):
    owner_a = User(
        email="org_a_owner@questarena.dev",
        username="org_a_owner",
        full_name="Owner A",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    owner_b = User(
        email="org_b_owner@questarena.dev",
        username="org_b_owner",
        full_name="Owner B",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    recruit = User(
        email="recruit_v24@questarena.dev",
        username="recruit_v24",
        full_name="Recruit V24",
        hashed_password="h",
        role=UserRole.USER,
        xp=450,
    )
    db_session.add_all([owner_a, owner_b, recruit])
    db_session.commit()
    db_session.refresh(owner_a)
    db_session.refresh(owner_b)
    db_session.refresh(recruit)

    org_a = Organization(name="Alpha Corp", slug="alpha-corp-v24", invite_code="ALPHAV24", owner_id=owner_a.id)
    org_b = Organization(name="Beta Corp", slug="beta-corp-v24", invite_code="BETAV24", owner_id=owner_b.id)
    db_session.add_all([org_a, org_b])
    db_session.commit()
    db_session.refresh(org_a)
    db_session.refresh(org_b)

    db_session.add(OrganizationMember(organization_id=org_a.id, user_id=owner_a.id, role=OrgMemberRole.ADMIN))
    db_session.add(OrganizationMember(organization_id=org_b.id, user_id=owner_b.id, role=OrgMemberRole.ADMIN))
    db_session.commit()

    token_a = create_access_token(owner_a.id, owner_a.role.value)
    token_b = create_access_token(owner_b.id, owner_b.role.value)

    # Bulk onboard recruit + unknown email into Org A
    onboard = client.post(
        f"/api/v1/organizations/v2/{org_a.id}/bulk-onboard",
        json={"emails": ["recruit_v24@questarena.dev", "missing@questarena.dev"]},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert onboard.status_code == 200
    assert onboard.json()["added"] == ["recruit_v24@questarena.dev"]
    assert onboard.json()["not_found"] == ["missing@questarena.dev"]

    # Create assessment campaign in Org A
    camp = client.post(
        f"/api/v1/organizations/v2/{org_a.id}/campaigns",
        json={"title": "Q4 Hiring Assessment", "challenge_ids": [1, 2]},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert camp.status_code == 201
    assert camp.json()["title"] == "Q4 Hiring Assessment"

    # Update tenant config in Org A
    cfg = client.put(
        f"/api/v1/organizations/v2/{org_a.id}/config",
        json={"max_members": 500, "sso_domain": "alpha.edu", "allow_public_profile_export": False},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert cfg.status_code == 200
    assert cfg.json()["sso_domain"] == "alpha.edu"

    # Audit logs & CSV export in Org A
    logs = client.get(
        f"/api/v1/organizations/v2/{org_a.id}/audit-logs",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert logs.status_code == 200
    assert len(logs.json()) >= 3

    csv_resp = client.get(
        f"/api/v1/organizations/v2/{org_a.id}/export.csv",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert csv_resp.status_code == 200
    assert "recruit_v24@questarena.dev" in csv_resp.text

    # Cross-organization isolation: Owner B is blocked (403) from all Org A enterprise endpoints
    assert (
        client.get(
            f"/api/v1/organizations/v2/{org_a.id}/campaigns",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/organizations/v2/{org_a.id}/audit-logs",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/organizations/v2/{org_a.id}/export.csv",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 403
    )

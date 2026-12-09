def test_org_departments_invitations_monitoring_and_isolation(client):
    owner_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "org_owner_v11@questarena.dev",
            "username": "orgownerv11",
            "password": "Password123!",
            "full_name": "Org Owner V11",
        },
    )
    invitee_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "org_invitee_v11@questarena.dev",
            "username": "orginviteev11",
            "password": "Password123!",
            "full_name": "Org Invitee V11",
        },
    )
    outsider_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "outsider_v11@questarena.dev",
            "username": "outsiderv11",
            "password": "Password123!",
            "full_name": "Outsider V11",
        },
    )
    h_owner = {"Authorization": f"Bearer {owner_reg.json()['tokens']['access_token']}"}
    h_invitee = {"Authorization": f"Bearer {invitee_reg.json()['tokens']['access_token']}"}
    h_outsider = {"Authorization": f"Bearer {outsider_reg.json()['tokens']['access_token']}"}

    org = client.post(
        "/api/v1/organizations",
        json={"name": "V11 Engineering Academy", "description": "Tenant isolated org"},
        headers=h_owner,
    )
    assert org.status_code == 201
    org_id = org.json()["id"]

    # Tenant isolation: outsider gets 403
    assert client.get(f"/api/v1/organizations/{org_id}/departments", headers=h_outsider).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_id}/leaderboard", headers=h_outsider).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_id}/monitoring", headers=h_outsider).status_code == 403

    # Create department
    dept = client.post(
        f"/api/v1/organizations/{org_id}/departments",
        json={"name": "Backend Systems", "description": "Distributed APIs"},
        headers=h_owner,
    )
    assert dept.status_code == 201

    # Invite member and accept
    inv = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"invited_email": "org_invitee_v11@questarena.dev", "role": "member"},
        headers=h_owner,
    )
    assert inv.status_code == 201
    token = inv.json()["token"]

    # Wrong user cannot accept
    assert (
        client.post("/api/v1/organizations/invitations/accept", json={"token": token}, headers=h_outsider).status_code
        == 403
    )

    acc = client.post("/api/v1/organizations/invitations/accept", json={"token": token}, headers=h_invitee)
    assert acc.status_code == 200
    assert acc.json()["organization_id"] == org_id

    lb = client.get(f"/api/v1/organizations/{org_id}/leaderboard", headers=h_invitee)
    assert lb.status_code == 200
    assert len(lb.json()) == 2

    mon = client.get(f"/api/v1/organizations/{org_id}/monitoring", headers=h_owner)
    assert mon.status_code == 200
    assert len(mon.json()["participants"]) == 2

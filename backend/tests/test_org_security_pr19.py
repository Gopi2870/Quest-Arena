def _reg(client, email: str, username: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}, data["user"]["id"]


def test_org_cross_tenant_isolation_and_negative_authorization(client):
    h_owner_a, _ = _reg(client, "org_owner_a@test.com", "org_owner_a")
    h_member_a, member_a_id = _reg(client, "org_member_a@test.com", "org_member_a")
    h_owner_b, owner_b_id = _reg(client, "org_owner_b@test.com", "org_owner_b")

    org_a = client.post(
        "/api/v1/organizations",
        json={"name": "Alpha Tenant Org", "description": "Org A"},
        headers=h_owner_a,
    ).json()
    org_b = client.post(
        "/api/v1/organizations",
        json={"name": "Beta Tenant Org", "description": "Org B"},
        headers=h_owner_b,
    ).json()
    org_a_id = org_a["id"]
    org_b_id = org_b["id"]

    # Member A joins Org A as regular MEMBER
    join_res = client.post(
        "/api/v1/organizations/join",
        json={"invite_code": org_a["invite_code"]},
        headers=h_member_a,
    )
    assert join_res.status_code == 200

    # 1. Cross-org access prevention: Owner B gets 403 on all Org A endpoints
    for method, url, body in [
        ("GET", f"/api/v1/organizations/{org_a_id}/departments", None),
        ("POST", f"/api/v1/organizations/{org_a_id}/departments", {"name": "Sneaky Dept"}),
        ("GET", f"/api/v1/organizations/{org_a_id}/invitations", None),
        ("POST", f"/api/v1/organizations/{org_a_id}/invitations", {"invited_email": "x@test.com"}),
        ("GET", f"/api/v1/organizations/{org_a_id}/monitoring", None),
        ("POST", f"/api/v1/organizations/v2/{org_a_id}/bulk-onboard", {"emails": ["org_owner_b@test.com"]}),
        ("GET", f"/api/v1/organizations/v2/{org_a_id}/campaigns", None),
        ("GET", f"/api/v1/organizations/v2/{org_a_id}/audit-logs", None),
        ("GET", f"/api/v1/organizations/v2/{org_a_id}/config", None),
    ]:
        resp = client.request(method, url, json=body, headers=h_owner_b)
        assert resp.status_code == 403, f"Expected 403 for {method} {url}, got {resp.status_code}"

    # 2. Regular member of Org A gets 403 on admin-only endpoints
    for method, url, body in [
        ("POST", f"/api/v1/organizations/{org_a_id}/departments", {"name": "Member Dept"}),
        ("GET", f"/api/v1/organizations/{org_a_id}/invitations", None),
        ("POST", f"/api/v1/organizations/{org_a_id}/invitations", {"invited_email": "x@test.com"}),
        ("POST", f"/api/v1/organizations/v2/{org_a_id}/bulk-onboard", {"emails": ["org_owner_b@test.com"]}),
        ("GET", f"/api/v1/organizations/v2/{org_a_id}/audit-logs", None),
    ]:
        resp = client.request(method, url, json=body, headers=h_member_a)
        assert resp.status_code == 403, f"Expected 403 for member {method} {url}, got {resp.status_code}"

    # 3. Cross-org resource injection prevention
    cohort_a = client.post(
        f"/api/v1/organizations/{org_a_id}/cohorts",
        json={"name": "Cohort A"},
        headers=h_owner_a,
    ).json()
    cohort_b = client.post(
        f"/api/v1/organizations/{org_b_id}/cohorts",
        json={"name": "Cohort B"},
        headers=h_owner_b,
    ).json()

    # Owner A cannot add Owner B (non-member) to Cohort A
    bad_cohort_member = client.post(
        f"/api/v1/organizations/{org_a_id}/cohorts/{cohort_a['id']}/members",
        json={"user_id": owner_b_id},
        headers=h_owner_a,
    )
    assert bad_cohort_member.status_code == 400

    # Owner A cannot set Owner B as department head in Org A
    bad_dept_head = client.post(
        f"/api/v1/organizations/{org_a_id}/departments",
        json={"name": "Engineering", "head_user_id": owner_b_id},
        headers=h_owner_a,
    )
    assert bad_dept_head.status_code == 400

    # Owner A CAN set Member A as department head
    good_dept = client.post(
        f"/api/v1/organizations/{org_a_id}/departments",
        json={"name": "Engineering", "head_user_id": member_a_id},
        headers=h_owner_a,
    )
    assert good_dept.status_code == 201

    # Owner B creates a private challenge in Org B; Owner A cannot attach it or Cohort B to Org A campaign
    priv_ch_b = client.post(
        f"/api/v1/organizations/{org_b_id}/challenges",
        json={
            "title": "Secret Org B Challenge",
            "description": "Private assessment",
            "category": "quiz",
            "difficulty": "medium",
            "xp_reward": 100,
            "config": {"questions": []},
        },
        headers=h_owner_b,
    ).json()

    bad_campaign_cohort = client.post(
        f"/api/v1/organizations/v2/{org_a_id}/campaigns",
        json={"title": "Cross-Org Cohort Campaign", "cohort_id": cohort_b["id"]},
        headers=h_owner_a,
    )
    assert bad_campaign_cohort.status_code == 404

    bad_campaign_challenge = client.post(
        f"/api/v1/organizations/v2/{org_a_id}/campaigns",
        json={"title": "Cross-Org Challenge Campaign", "challenge_ids": [priv_ch_b["id"]]},
        headers=h_owner_a,
    )
    assert bad_campaign_challenge.status_code == 403

    # Owner A cannot revoke Owner B's invitation
    inv_b = client.post(
        f"/api/v1/organizations/{org_b_id}/invitations",
        json={"invited_email": "someone@test.com", "role": "member"},
        headers=h_owner_b,
    ).json()
    bad_revoke = client.delete(
        f"/api/v1/organizations/{org_a_id}/invitations/{inv_b['id']}",
        headers=h_owner_a,
    )
    assert bad_revoke.status_code == 404


def test_org_bulk_onboard_validation_capacity_and_audit_logs(client):
    h_owner, _ = _reg(client, "cap_owner@test.com", "cap_owner")
    h_admin, _ = _reg(client, "cap_admin@test.com", "cap_admin")
    _reg(client, "cap_u1@test.com", "cap_u1")
    _reg(client, "cap_u2@test.com", "cap_u2")
    _reg(client, "cap_u3@test.com", "cap_u3")
    _reg(client, "cap_u4@test.com", "cap_u4")

    org = client.post(
        "/api/v1/organizations",
        json={"name": "Capacity Org", "description": "Tenant cap test"},
        headers=h_owner,
    ).json()
    org_id = org["id"]

    # Owner promotes cap_admin via bulk-onboard
    res_admin = client.post(
        f"/api/v1/organizations/v2/{org_id}/bulk-onboard",
        json={"emails": ["cap_admin@test.com"], "role": "admin"},
        headers=h_owner,
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["added"] == ["cap_admin@test.com"]

    # Non-owner admin cannot bulk-onboard or invite as OWNER
    owner_escalation = client.post(
        f"/api/v1/organizations/v2/{org_id}/bulk-onboard",
        json={"emails": ["cap_u1@test.com"], "role": "owner"},
        headers=h_admin,
    )
    assert owner_escalation.status_code == 403

    inv_escalation = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"invited_email": "cap_u1@test.com", "role": "owner"},
        headers=h_admin,
    )
    assert inv_escalation.status_code == 403

    # Configure max_members = 5 (currently 2 members: owner + admin)
    cfg_res = client.put(
        f"/api/v1/organizations/v2/{org_id}/config",
        json={"max_members": 5, "allow_public_profile_export": True, "sso_domain": "cap.edu"},
        headers=h_owner,
    )
    assert cfg_res.status_code == 200

    # Bulk onboard with invalid email, missing user, duplicate, and valid users within cap
    res_ok = client.post(
        f"/api/v1/organizations/v2/{org_id}/bulk-onboard",
        json={
            "emails": [
                "not-an-email",
                "cap_u1@test.com",
                "cap_u1@test.com",
                "missing@test.com",
                "cap_u2@test.com",
            ],
            "role": "member",
        },
        headers=h_admin,
    )
    assert res_ok.status_code == 200
    data = res_ok.json()
    assert data["added"] == ["cap_u1@test.com", "cap_u2@test.com"]
    assert data["invalid_emails"] == ["not-an-email"]
    assert data["not_found"] == ["missing@test.com"]

    # Now 4 members exist; adding 2 more exceeds max_members=5 -> 400
    res_over_cap = client.post(
        f"/api/v1/organizations/v2/{org_id}/bulk-onboard",
        json={"emails": ["cap_u3@test.com", "cap_u4@test.com"], "role": "member"},
        headers=h_admin,
    )
    assert res_over_cap.status_code == 400

    # Verify audit logs recorded
    logs_res = client.get(
        f"/api/v1/organizations/v2/{org_id}/audit-logs",
        headers=h_owner,
    )
    assert logs_res.status_code == 200
    actions = {entry["action"] for entry in logs_res.json()}
    assert "org.bulk_onboard" in actions
    assert "org.config.updated" in actions

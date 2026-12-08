def _reg(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_organization_private_challenges_and_analytics(client):
    owner_h = _reg(client, "orgowner@questarena.dev", "orgowner")
    member_h = _reg(client, "orgmem@questarena.dev", "orgmem")
    outsider_h = _reg(client, "outsider@questarena.dev", "outsider")

    org = client.post(
        "/api/v1/organizations",
        json={"name": "Acme Engineering", "description": "Internal hiring & skill arena"},
        headers=owner_h,
    )
    assert org.status_code == 201
    org_data = org.json()

    # Outsider cannot view org challenges or analytics
    assert client.get(f"/api/v1/organizations/{org_data['id']}/challenges", headers=outsider_h).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_data['id']}/analytics", headers=outsider_h).status_code == 403

    # Member joins via invite code
    join_res = client.post(
        "/api/v1/organizations/join",
        json={"invite_code": org_data["invite_code"]},
        headers=member_h,
    )
    assert join_res.status_code == 200

    # Owner creates private org challenge
    ch = client.post(
        f"/api/v1/organizations/{org_data['id']}/challenges",
        json={
            "title": "Acme Backend Assessment",
            "description": "Private Python coding test for Acme.",
            "category": "coding",
            "config": {"test_cases": [{"input": "7\n", "expected_output": "14"}]},
        },
        headers=owner_h,
    )
    assert ch.status_code == 201
    assert ch.json()["is_private"] is True

    # Public challenge list must NOT expose private org challenge
    public_list = client.get("/api/v1/challenges").json()
    assert all(c["id"] != ch.json()["id"] for c in public_list)

    # Member submits and passes
    sub = client.post(
        f"/api/v1/challenges/{ch.json()['id']}/submissions",
        json={"payload": {"language": "python", "code": "print(int(input()) * 2)"}},
        headers=member_h,
    )
    assert sub.status_code == 201
    assert sub.json()["passed"] is True

    # Analytics reflects member & submission
    analytics = client.get(f"/api/v1/organizations/{org_data['id']}/analytics", headers=owner_h).json()
    assert analytics["member_count"] == 2
    assert analytics["private_challenges_count"] == 1
    assert analytics["total_submissions"] == 1
    assert analytics["pass_rate_percent"] == 100.0

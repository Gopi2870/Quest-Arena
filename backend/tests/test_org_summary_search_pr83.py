from fastapi.testclient import TestClient


def _reg(client: TestClient, email: str, username: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['tokens']['access_token']}"}


def test_organization_summary_and_member_search(client: TestClient):
    assert client.get("/api/v1/organizations/1/summary").status_code == 401
    assert client.get("/api/v1/organizations/1/members/search").status_code == 401

    h_owner = _reg(client, "o_own_pr83@questarena.dev", "o_own_pr83")
    h_mem = _reg(client, "o_mem_pr83@questarena.dev", "o_mem_pr83")
    h_out = _reg(client, "o_out_pr83@questarena.dev", "o_out_pr83")

    org = client.post(
        "/api/v1/organizations",
        json={"name": "PR83 Org", "description": "Org summary test"},
        headers=h_owner,
    ).json()
    org_id = org["id"]
    assert client.post("/api/v1/organizations/join", json={"invite_code": org["invite_code"]}, headers=h_mem).status_code == 200

    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/cohorts",
            json={"name": "Cohort Alpha", "description": "A"},
            headers=h_owner,
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/announcements",
            json={"title": "Welcome", "body": "Orientation starts Monday."},
            headers=h_owner,
        ).status_code
        == 201
    )

    assert client.get(f"/api/v1/organizations/{org_id}/summary", headers=h_out).status_code == 403
    assert client.get(f"/api/v1/organizations/{org_id}/members/search", headers=h_out).status_code == 403

    summary = client.get(f"/api/v1/organizations/{org_id}/summary", headers=h_mem)
    assert summary.status_code == 200
    s = summary.json()
    assert s["organization_id"] == org_id
    assert s["total_members"] == 2
    assert s["total_cohorts"] == 1
    assert s["total_announcements"] == 1

    search = client.get(f"/api/v1/organizations/{org_id}/members/search?q=o_mem", headers=h_owner)
    assert search.status_code == 200
    rows = search.json()
    assert len(rows) == 1
    assert rows[0]["username"] == "o_mem_pr83"

def _reg(client, email: str, username: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}, data["user"]["id"]


def test_org_cohort_members_listing_removal_and_announcement_delete(client):
    h_owner, _ = _reg(client, "coh_own_pr56@questarena.dev", "coh_own_pr56")
    h_mem, mem_id = _reg(client, "coh_mem_pr56@questarena.dev", "coh_mem_pr56")
    h_other, _ = _reg(client, "coh_oth_pr56@questarena.dev", "coh_oth_pr56")

    org = client.post(
        "/api/v1/organizations",
        json={"name": "PR56 Cohort Org", "description": "Org"},
        headers=h_owner,
    ).json()
    org_id = org["id"]
    assert client.post("/api/v1/organizations/join", json={"invite_code": org["invite_code"]}, headers=h_mem).status_code == 200

    cohort = client.post(
        f"/api/v1/organizations/{org_id}/cohorts",
        json={"name": "Fall 2026"},
        headers=h_owner,
    ).json()
    cid = cohort["id"]

    assert (
        client.post(
            f"/api/v1/organizations/{org_id}/cohorts/{cid}/members",
            json={"user_id": mem_id},
            headers=h_owner,
        ).status_code
        == 201
    )

    # Outsider blocked (403); member can list
    assert client.get(f"/api/v1/organizations/{org_id}/cohorts/{cid}/members", headers=h_other).status_code == 403
    members = client.get(f"/api/v1/organizations/{org_id}/cohorts/{cid}/members", headers=h_mem)
    assert members.status_code == 200
    assert len(members.json()) == 1

    # Regular member cannot remove from cohort (403); owner can remove (204)
    assert (
        client.delete(f"/api/v1/organizations/{org_id}/cohorts/{cid}/members/{mem_id}", headers=h_mem).status_code
        == 403
    )
    assert (
        client.delete(f"/api/v1/organizations/{org_id}/cohorts/{cid}/members/{mem_id}", headers=h_owner).status_code
        == 204
    )

    # Announcement create + non-admin delete blocked (403) + owner delete (204)
    ann = client.post(
        f"/api/v1/organizations/{org_id}/announcements",
        json={"title": "Welcome", "body": "Start your quests!"},
        headers=h_owner,
    ).json()
    assert client.delete(f"/api/v1/organizations/{org_id}/announcements/{ann['id']}", headers=h_mem).status_code == 403
    assert (
        client.delete(f"/api/v1/organizations/{org_id}/announcements/{ann['id']}", headers=h_owner).status_code == 204
    )

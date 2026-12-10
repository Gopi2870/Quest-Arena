def _reg(client, email: str, username: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": "Password123"},
    )
    assert res.status_code == 201
    data = res.json()
    return {"Authorization": f"Bearer {data['tokens']['access_token']}"}, data["user"]["id"]


def test_team_invite_regeneration_captain_transfer_and_member_removal(client):
    h_cap, cap_id = _reg(client, "cap_pr35@questarena.dev", "cap_pr35")
    h_mem, mem_id = _reg(client, "mem_pr35@questarena.dev", "mem_pr35")
    h_out, _ = _reg(client, "out_pr35@questarena.dev", "out_pr35")

    team = client.post(
        "/api/v1/teams",
        json={"name": "PR35 Titans"},
        headers=h_cap,
    )
    assert team.status_code == 201
    team_id = team.json()["id"]
    old_code = team.json()["invite_code"]

    # Member joins via invite code
    assert client.post("/api/v1/teams/join", json={"invite_code": old_code}, headers=h_mem).status_code == 200

    # Non-captain cannot regenerate invite or transfer captain (403)
    assert client.post(f"/api/v1/teams/{team_id}/regenerate-invite", headers=h_mem).status_code == 403
    assert (
        client.post(
            f"/api/v1/teams/{team_id}/transfer-captain",
            json={"new_captain_user_id": mem_id},
            headers=h_mem,
        ).status_code
        == 403
    )

    # Captain regenerates invite -> old code fails, new code works
    regen = client.post(f"/api/v1/teams/{team_id}/regenerate-invite", headers=h_cap)
    assert regen.status_code == 200
    new_code = regen.json()["invite_code"]
    assert new_code != old_code
    assert client.post("/api/v1/teams/join", json={"invite_code": old_code}, headers=h_out).status_code == 404

    # Captain cannot remove self before transferring captaincy
    assert client.delete(f"/api/v1/teams/{team_id}/members/{cap_id}", headers=h_cap).status_code == 400

    # Transfer captaincy to mem_pr35, then old captain can leave cleanly
    tr = client.post(
        f"/api/v1/teams/{team_id}/transfer-captain",
        json={"new_captain_user_id": mem_id},
        headers=h_cap,
    )
    assert tr.status_code == 200
    assert tr.json()["captain_id"] == mem_id

    rem = client.delete(f"/api/v1/teams/{team_id}/members/{cap_id}", headers=h_cap)
    assert rem.status_code == 200
    assert rem.json()["status"] == "removed"

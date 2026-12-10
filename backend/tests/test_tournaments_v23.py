from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.tournament import (
    MatchStatus,
    Team,
    Tournament,
    TournamentFormat,
    TournamentMatch,
    TournamentStatus,
)
from app.models.user import User, UserRole


def test_tournament_divisions_scheduling_and_dispute_resolution(client, db_session: Session):
    admin = User(
        email="tourn_admin@questarena.dev",
        username="tourn_admin",
        full_name="Tourn Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    player = User(
        email="tourn_player@questarena.dev",
        username="tourn_player",
        full_name="Tourn Player",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([admin, player])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(player)

    team_a = Team(name="Alpha Squad V23", invite_code="ALPHAV23", captain_id=admin.id)
    team_b = Team(name="Beta Squad V23", invite_code="BETAV23", captain_id=player.id)
    db_session.add_all([team_a, team_b])
    db_session.commit()
    db_session.refresh(team_a)
    db_session.refresh(team_b)

    t = Tournament(
        title="Grand Championship V23",
        description="Tiered championship",
        format=TournamentFormat.SINGLE_ELIMINATION,
        status=TournamentStatus.ACTIVE,
        creator_id=admin.id,
    )
    db_session.add(t)
    db_session.commit()
    db_session.refresh(t)

    match = TournamentMatch(
        tournament_id=t.id,
        round_number=1,
        match_order=1,
        team_a_id=team_a.id,
        team_b_id=team_b.id,
        winner_team_id=team_a.id,
        status=MatchStatus.COMPLETED,
    )
    db_session.add(match)
    db_session.commit()
    db_session.refresh(match)

    admin_token = create_access_token(admin.id, admin.role.value)
    player_token = create_access_token(player.id, player.role.value)

    # Create Gold division
    div = client.post(
        f"/api/v1/tournaments/v2/{t.id}/divisions",
        json={"name": "Gold Division", "min_elo": 1400, "max_elo": 2400, "max_teams": 16},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert div.status_code == 201
    assert div.json()["name"] == "Gold Division"

    divs = client.get(f"/api/v1/tournaments/v2/{t.id}/divisions")
    assert divs.status_code == 200
    assert len(divs.json()) == 1

    # Schedule match
    sched = client.put(
        f"/api/v1/tournaments/v2/matches/{match.id}/schedule",
        json={"scheduled_at": "2026-12-20T18:00:00Z", "arena_room": "colosseum-1"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert sched.status_code == 200
    assert sched.json()["arena_room"] == "colosseum-1"

    # Player raises a dispute
    dispute = client.post(
        f"/api/v1/tournaments/v2/matches/{match.id}/disputes",
        json={"reason": "Tiebreaker test case score was misrecorded", "evidence_url": "https://example.com/log"},
        headers={"Authorization": f"Bearer {player_token}"},
    )
    assert dispute.status_code == 201
    dispute_id = dispute.json()["id"]

    # Admin resolves & overturns winner to team_b
    resolved = client.post(
        f"/api/v1/tournaments/v2/disputes/{dispute_id}/resolve",
        json={
            "decision": "resolved_overturned",
            "resolution_notes": "Verified tiebreaker replay; Beta Squad wins.",
            "override_winner_team_id": team_b.id,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved_overturned"

    db_session.refresh(match)
    assert match.winner_team_id == team_b.id

    history = client.get("/api/v1/tournaments/v2/matches/history")
    assert history.status_code == 200
    assert any(m["match_id"] == match.id and m["winner_team_id"] == team_b.id for m in history.json())

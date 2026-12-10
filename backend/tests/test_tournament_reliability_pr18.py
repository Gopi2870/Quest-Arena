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


def test_tournament_atomic_result_unassigned_slot_and_round_robin_completion(client, db_session: Session):
    admin = User(
        email="tr_pr18@questarena.dev",
        username="tr_pr18",
        full_name="Tournament Admin",
        hashed_password="h",
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    t1 = Team(name="PR18 Team A", invite_code="PR18A", captain_id=admin.id)
    t2 = Team(name="PR18 Team B", invite_code="PR18B", captain_id=admin.id)
    db_session.add_all([t1, t2])
    db_session.commit()
    db_session.refresh(t1)
    db_session.refresh(t2)

    rr = Tournament(
        title="Round Robin PR18",
        description="RR auto completion",
        format=TournamentFormat.ROUND_ROBIN,
        status=TournamentStatus.ACTIVE,
        creator_id=admin.id,
    )
    db_session.add(rr)
    db_session.commit()
    db_session.refresh(rr)

    unassigned = TournamentMatch(
        tournament_id=rr.id,
        round_number=1,
        match_order=1,
        team_a_id=t1.id,
        team_b_id=None,
        status=MatchStatus.PENDING,
    )
    ready_match = TournamentMatch(
        tournament_id=rr.id,
        round_number=1,
        match_order=2,
        team_a_id=t1.id,
        team_b_id=t2.id,
        status=MatchStatus.PENDING,
    )
    db_session.add_all([unassigned, ready_match])
    db_session.commit()
    db_session.refresh(unassigned)
    db_session.refresh(ready_match)

    token = create_access_token(admin.id, admin.role.value)

    # Cannot report unassigned bracket slot
    bad = client.post(
        f"/api/v1/tournaments/{rr.id}/matches/{unassigned.id}/result",
        json={"winner_team_id": t1.id, "score_a": 1, "score_b": 0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad.status_code == 400

    # Clean up unassigned match so ready_match is the final pending match in RR
    db_session.delete(unassigned)
    db_session.commit()

    win = client.post(
        f"/api/v1/tournaments/{rr.id}/matches/{ready_match.id}/result",
        json={"winner_team_id": t2.id, "score_a": 2, "score_b": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert win.status_code == 200
    assert win.json()["winner_team_id"] == t2.id

    # Duplicate report -> 400/409 (tournament now completed)
    dup = client.post(
        f"/api/v1/tournaments/{rr.id}/matches/{ready_match.id}/result",
        json={"winner_team_id": t2.id, "score_a": 2, "score_b": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dup.status_code in {400, 409}

    db_session.refresh(rr)
    assert rr.status == TournamentStatus.COMPLETED
    assert rr.winner_team_id == t2.id

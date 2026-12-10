from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.tournament import (
    MatchStatus,
    Team,
    TeamMember,
    Tournament,
    TournamentFormat,
    TournamentMatch,
    TournamentStatus,
)
from app.models.user import User, UserRole


def test_my_tournament_matches_and_stats(client: TestClient, db_session: Session):
    assert client.get("/api/v1/tournaments/v2/my-matches").status_code == 401
    assert client.get("/api/v1/tournaments/v2/my-stats").status_code == 401

    u1 = User(
        email="p1_pr61@questarena.dev",
        username="p1_pr61",
        full_name="Player One",
        hashed_password="h",
        role=UserRole.USER,
    )
    u2 = User(
        email="p2_pr61@questarena.dev",
        username="p2_pr61",
        full_name="Player Two",
        hashed_password="h",
        role=UserRole.USER,
    )
    u_empty = User(
        email="p3_pr61@questarena.dev",
        username="p3_pr61",
        full_name="Player Three",
        hashed_password="h",
        role=UserRole.USER,
    )
    db_session.add_all([u1, u2, u_empty])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)
    db_session.refresh(u_empty)

    h_empty = {"Authorization": f"Bearer {create_access_token(str(u_empty.id), role=u_empty.role.value)}"}
    assert client.get("/api/v1/tournaments/v2/my-matches", headers=h_empty).json() == []
    assert client.get("/api/v1/tournaments/v2/my-stats", headers=h_empty).json() == {
        "tournaments_entered": 0,
        "matches_played": 0,
        "wins": 0,
        "losses": 0,
        "win_rate": 0.0,
    }

    t1 = Team(name="Alpha PR61", invite_code="ALP61", captain_id=u1.id)
    t2 = Team(name="Beta PR61", invite_code="BET61", captain_id=u2.id)
    db_session.add_all([t1, t2])
    db_session.commit()
    db_session.refresh(t1)
    db_session.refresh(t2)

    db_session.add_all([TeamMember(team_id=t1.id, user_id=u1.id), TeamMember(team_id=t2.id, user_id=u2.id)])

    tourney = Tournament(
        title="PR61 Arena Cup",
        description="Test tournament",
        format=TournamentFormat.SINGLE_ELIMINATION,
        status=TournamentStatus.ACTIVE,
        creator_id=u1.id,
    )
    db_session.add(tourney)
    db_session.commit()
    db_session.refresh(tourney)

    m1 = TournamentMatch(
        tournament_id=tourney.id,
        round_number=1,
        match_order=1,
        team_a_id=t1.id,
        team_b_id=t2.id,
        winner_team_id=t1.id,
        status=MatchStatus.COMPLETED,
    )
    m2 = TournamentMatch(
        tournament_id=tourney.id,
        round_number=2,
        match_order=1,
        team_a_id=t1.id,
        team_b_id=t2.id,
        winner_team_id=None,
        status=MatchStatus.PENDING,
    )
    db_session.add_all([m1, m2])
    db_session.commit()

    h1 = {"Authorization": f"Bearer {create_access_token(str(u1.id), role=u1.role.value)}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(u2.id), role=u2.role.value)}"}

    matches1 = client.get("/api/v1/tournaments/v2/my-matches", headers=h1)
    assert matches1.status_code == 200
    rows1 = matches1.json()
    assert len(rows1) == 2
    assert rows1[0]["tournament_title"] == "PR61 Arena Cup"
    assert any(r["did_win"] is True for r in rows1)
    assert any(r["did_win"] is None for r in rows1)

    stats1 = client.get("/api/v1/tournaments/v2/my-stats", headers=h1).json()
    assert stats1 == {
        "tournaments_entered": 1,
        "matches_played": 1,
        "wins": 1,
        "losses": 0,
        "win_rate": 100.0,
    }

    stats2 = client.get("/api/v1/tournaments/v2/my-stats", headers=h2).json()
    assert stats2 == {
        "tournaments_entered": 1,
        "matches_played": 1,
        "wins": 0,
        "losses": 1,
        "win_rate": 0.0,
    }

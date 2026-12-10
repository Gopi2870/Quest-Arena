from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.tournament import (
    MatchStatus,
    Tournament,
    TournamentFormat,
    TournamentMatch,
    TournamentStatus,
)
from app.models.tournament_v23 import MatchDispute
from app.models.user import User, UserRole


def test_tournament_bracket_summary_and_disputes_listing(client, db_session: Session):
    org = User(
        email="t_org_pr46@questarena.dev",
        username="t_org_pr46",
        full_name="T Org",
        hashed_password="h",
        role=UserRole.ORG_ADMIN,
    )
    db_session.add(org)
    db_session.commit()
    db_session.refresh(org)

    t = Tournament(
        title="PR46 Bracket Cup",
        description="Bracket summary test",
        format=TournamentFormat.SINGLE_ELIMINATION,
        status=TournamentStatus.ACTIVE,
        creator_id=org.id,
    )
    db_session.add(t)
    db_session.commit()
    db_session.refresh(t)

    m1 = TournamentMatch(tournament_id=t.id, round_number=1, match_order=1, status=MatchStatus.COMPLETED)
    m2 = TournamentMatch(tournament_id=t.id, round_number=1, match_order=2, status=MatchStatus.PENDING)
    m3 = TournamentMatch(tournament_id=t.id, round_number=2, match_order=1, status=MatchStatus.PENDING)
    db_session.add_all([m1, m2, m3])
    db_session.commit()
    db_session.refresh(m1)

    db_session.add(MatchDispute(tournament_id=t.id, match_id=m1.id, raised_by_id=org.id, reason="Latency spike"))
    db_session.commit()

    h_org = {"Authorization": f"Bearer {create_access_token(org.id, org.role.value)}"}
    summary = client.get(f"/api/v1/tournaments/v2/{t.id}/bracket-summary", headers=h_org)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_matches"] == 3
    assert s["completed_matches"] == 1
    assert s["completion_percent"] == 33.33
    assert len(s["rounds"]) == 2
    assert s["rounds"][0]["completed"] == 1

    disputes = client.get(f"/api/v1/tournaments/v2/{t.id}/disputes", headers=h_org)
    assert disputes.status_code == 200
    assert len(disputes.json()) == 1
    assert disputes.json()[0]["reason"] == "Latency spike"

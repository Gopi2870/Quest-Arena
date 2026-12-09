from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.tournament import (
    MatchStatus,
    Team,
    TeamMember,
    Tournament,
    TournamentEntry,
    TournamentMatch,
    TournamentStatus,
)
from app.models.user import User, UserRole
from app.services.gamification_service import award_xp

router = APIRouter(prefix="/tournaments", tags=["Teams & Tournaments"])


@router.get("/{tournament_id}/league-table")
def get_tournament_league_table(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")

    entries = list(
        db.scalars(select(TournamentEntry).where(TournamentEntry.tournament_id == tournament_id)).all()
    )
    team_ids = [e.team_id for e in entries]
    teams_map = {
        t.id: t.name
        for t in db.scalars(select(Team).where(Team.id.in_(team_ids))).all()
    } if team_ids else {}

    stats: dict[int, dict] = {
        tid: {
            "team_id": tid,
            "team_name": teams_map.get(tid, f"Team #{tid}"),
            "played": 0,
            "wins": 0,
            "losses": 0,
            "points": 0,
            "score_for": 0,
            "score_against": 0,
            "score_diff": 0,
        }
        for tid in team_ids
    }

    matches = list(
        db.scalars(
            select(TournamentMatch).where(
                TournamentMatch.tournament_id == tournament_id,
                TournamentMatch.status == MatchStatus.COMPLETED,
            )
        ).all()
    )
    for m in matches:
        if m.team_a_id and m.team_a_id in stats:
            stats[m.team_a_id]["played"] += 1
            stats[m.team_a_id]["score_for"] += m.score_a
            stats[m.team_a_id]["score_against"] += m.score_b
            if m.winner_team_id == m.team_a_id:
                stats[m.team_a_id]["wins"] += 1
                stats[m.team_a_id]["points"] += 3
            elif m.winner_team_id is not None:
                stats[m.team_a_id]["losses"] += 1
        if m.team_b_id and m.team_b_id in stats:
            stats[m.team_b_id]["played"] += 1
            stats[m.team_b_id]["score_for"] += m.score_b
            stats[m.team_b_id]["score_against"] += m.score_a
            if m.winner_team_id == m.team_b_id:
                stats[m.team_b_id]["wins"] += 1
                stats[m.team_b_id]["points"] += 3
            elif m.winner_team_id is not None:
                stats[m.team_b_id]["losses"] += 1

    table = list(stats.values())
    for row in table:
        row["score_diff"] = row["score_for"] - row["score_against"]

    table.sort(key=lambda r: (-r["points"], -r["wins"], -r["score_diff"], r["team_id"]))
    for idx, row in enumerate(table, start=1):
        row["rank"] = idx
    return {"tournament_id": tournament_id, "title": tournament.title, "standings": table}


@router.get("/{tournament_id}/analytics")
def get_tournament_analytics(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")

    entries_count = len(
        list(db.scalars(select(TournamentEntry.id).where(TournamentEntry.tournament_id == tournament_id)).all())
    )
    matches = list(
        db.scalars(select(TournamentMatch).where(TournamentMatch.tournament_id == tournament_id)).all()
    )
    completed = [m for m in matches if m.status == MatchStatus.COMPLETED]
    rounds = sorted({m.round_number for m in matches})
    completion_rate = round((len(completed) / len(matches)) * 100.0, 2) if matches else 0.0

    return {
        "tournament_id": tournament.id,
        "title": tournament.title,
        "format": tournament.format.value,
        "status": tournament.status.value,
        "registered_teams": entries_count,
        "max_teams": tournament.max_teams,
        "total_matches": len(matches),
        "completed_matches": len(completed),
        "completion_rate_percent": completion_rate,
        "rounds": rounds,
        "winner_team_id": tournament.winner_team_id,
    }


@router.post("/{tournament_id}/distribute-prizes")
def distribute_tournament_prizes(
    tournament_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tournament = db.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    if tournament.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organizer or admin access required")
    if tournament.status != TournamentStatus.COMPLETED or not tournament.winner_team_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tournament must be completed with a winner before prize distribution",
        )

    members = list(
        db.scalars(select(TeamMember).where(TeamMember.team_id == tournament.winner_team_id)).all()
    )
    awarded_users = []
    for m in members:
        tx = award_xp(
            db,
            user_id=m.user_id,
            amount=tournament.xp_prize,
            reason=f"Tournament champion prize: {tournament.title}",
            reference_key=f"tournament_prize:{tournament.id}:{m.user_id}",
        )
        if tx is not None:
            awarded_users.append(m.user_id)
    db.commit()
    return {
        "tournament_id": tournament.id,
        "winner_team_id": tournament.winner_team_id,
        "xp_prize": tournament.xp_prize,
        "newly_awarded_user_ids": awarded_users,
    }

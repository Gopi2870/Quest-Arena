from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db, transactional
from app.core.security import get_current_user, require_roles
from app.models.tournament import MatchStatus, TeamMember, Tournament, TournamentMatch
from app.models.tournament_v23 import MatchDispute, MatchSchedule, TournamentDivision
from app.models.user import User, UserRole

router = APIRouter(prefix="/tournaments/v2", tags=["Tournaments v2"])


class DivisionCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    min_elo: int = Field(default=0, ge=0, le=4000)
    max_elo: int = Field(default=3000, ge=0, le=5000)
    max_teams: int = Field(default=16, ge=2, le=128)


class MatchScheduleRequest(BaseModel):
    scheduled_at: datetime
    arena_room: str = Field(default="main-stage", min_length=2, max_length=80)


class DisputeCreateRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)
    evidence_url: str = Field(default="", max_length=500)


class DisputeResolveRequest(BaseModel):
    decision: str = Field(pattern="^(resolved_upheld|resolved_overturned)$")
    resolution_notes: str = Field(default="", max_length=1000)
    override_winner_team_id: int | None = None


@router.post("/{tournament_id}/divisions", status_code=status.HTTP_201_CREATED)
def create_division(
    tournament_id: int,
    payload: DivisionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tournament = db.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    if tournament.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to configure divisions")
    if payload.min_elo > payload.max_elo:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="min_elo cannot exceed max_elo")

    div = TournamentDivision(
        tournament_id=tournament_id,
        name=payload.name,
        min_elo=payload.min_elo,
        max_elo=payload.max_elo,
        max_teams=payload.max_teams,
    )
    db.add(div)
    db.commit()
    db.refresh(div)
    return {
        "id": div.id,
        "tournament_id": div.tournament_id,
        "name": div.name,
        "min_elo": div.min_elo,
        "max_elo": div.max_elo,
        "max_teams": div.max_teams,
    }


@router.get("/{tournament_id}/divisions")
def list_divisions(tournament_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(
        select(TournamentDivision)
        .where(TournamentDivision.tournament_id == tournament_id)
        .order_by(TournamentDivision.min_elo.asc())
    ).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "min_elo": d.min_elo,
            "max_elo": d.max_elo,
            "max_teams": d.max_teams,
        }
        for d in rows
    ]


@router.put("/matches/{match_id}/schedule")
def schedule_match(
    match_id: int,
    payload: MatchScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.get(TournamentMatch, match_id)
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    tournament = db.get(Tournament, match.tournament_id)
    if tournament and tournament.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to schedule match")

    existing = db.scalar(select(MatchSchedule).where(MatchSchedule.match_id == match_id))
    if existing:
        existing.scheduled_at = payload.scheduled_at
        existing.arena_room = payload.arena_room
        existing.updated_by_id = current_user.id
        existing.updated_at = datetime.now(UTC)
        sched = existing
    else:
        sched = MatchSchedule(
            match_id=match_id,
            scheduled_at=payload.scheduled_at,
            arena_room=payload.arena_room,
            updated_by_id=current_user.id,
        )
        db.add(sched)
    db.commit()
    db.refresh(sched)
    return {
        "match_id": sched.match_id,
        "scheduled_at": sched.scheduled_at.isoformat(),
        "arena_room": sched.arena_room,
    }


@router.post("/matches/{match_id}/disputes", status_code=status.HTTP_201_CREATED)
def raise_match_dispute(
    match_id: int,
    payload: DisputeCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.get(TournamentMatch, match_id)
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    dispute = MatchDispute(
        tournament_id=match.tournament_id,
        match_id=match.id,
        raised_by_id=current_user.id,
        reason=payload.reason,
        evidence_url=payload.evidence_url,
        status="open",
    )
    db.add(dispute)
    db.commit()
    db.refresh(dispute)
    return {
        "id": dispute.id,
        "match_id": dispute.match_id,
        "status": dispute.status,
        "reason": dispute.reason,
    }


@router.get("/{tournament_id}/disputes")
def list_tournament_disputes(
    tournament_id: int,
    _mod: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    disputes = db.scalars(
        select(MatchDispute)
        .where(MatchDispute.tournament_id == tournament_id)
        .order_by(MatchDispute.created_at.desc())
    ).all()
    return [
        {
            "id": d.id,
            "match_id": d.match_id,
            "raised_by_id": d.raised_by_id,
            "reason": d.reason,
            "status": d.status,
            "resolution_notes": d.resolution_notes,
        }
        for d in disputes
    ]


@router.post("/disputes/{dispute_id}/resolve")
def resolve_match_dispute(
    dispute_id: int,
    payload: DisputeResolveRequest,
    moderator: User = Depends(require_roles(UserRole.ADMIN, UserRole.ORG_ADMIN, UserRole.REVIEWER)),
    db: Session = Depends(get_db),
):
    dispute = db.get(MatchDispute, dispute_id)
    if not dispute:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispute not found")
    if dispute.status != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Dispute already resolved")

    with transactional(db):
        dispute.status = payload.decision
        dispute.resolution_notes = payload.resolution_notes
        dispute.resolved_by_id = moderator.id
        dispute.resolved_at = datetime.now(UTC)

        if payload.decision == "resolved_overturned" and payload.override_winner_team_id is not None:
            match = db.get(TournamentMatch, dispute.match_id)
            if match:
                match.winner_team_id = payload.override_winner_team_id
                match.status = MatchStatus.COMPLETED

    db.refresh(dispute)
    return {
        "id": dispute.id,
        "status": dispute.status,
        "resolution_notes": dispute.resolution_notes,
    }


@router.get("/matches/history")
def recent_match_history(db: Session = Depends(get_db)):
    """Return recent completed tournament matches across the platform."""
    matches = db.scalars(
        select(TournamentMatch)
        .where(TournamentMatch.status == MatchStatus.COMPLETED)
        .order_by(TournamentMatch.id.desc())
        .limit(30)
    ).all()
    return [
        {
            "match_id": m.id,
            "tournament_id": m.tournament_id,
            "round_number": m.round_number,
            "team_a_id": m.team_a_id,
            "team_b_id": m.team_b_id,
            "winner_team_id": m.winner_team_id,
        }
        for m in matches
    ]


@router.get("/{tournament_id}/bracket-summary")
def get_bracket_summary(tournament_id: int, db: Session = Depends(get_db)):
    tournament = db.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    matches = list(
        db.scalars(
            select(TournamentMatch)
            .where(TournamentMatch.tournament_id == tournament_id)
            .order_by(TournamentMatch.round_number.asc(), TournamentMatch.id.asc())
        ).all()
    )
    rounds: dict[int, dict] = {}
    completed_total = 0
    for m in matches:
        r = rounds.setdefault(m.round_number, {"round_number": m.round_number, "total": 0, "completed": 0, "pending": 0})
        r["total"] += 1
        if m.status == MatchStatus.COMPLETED:
            r["completed"] += 1
            completed_total += 1
        else:
            r["pending"] += 1
    total_matches = len(matches)
    pct = round((completed_total / total_matches) * 100.0, 2) if total_matches > 0 else 0.0
    return {
        "tournament_id": tournament.id,
        "title": tournament.title,
        "status": tournament.status.value,
        "total_matches": total_matches,
        "completed_matches": completed_total,
        "completion_percent": pct,
        "rounds": list(rounds.values()),
    }


@router.get("/my-matches")
def get_my_tournament_matches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team_ids = list(db.scalars(select(TeamMember.team_id).where(TeamMember.user_id == current_user.id)).all())
    if not team_ids:
        return []
    matches = list(
        db.scalars(
            select(TournamentMatch)
            .where(or_(TournamentMatch.team_a_id.in_(team_ids), TournamentMatch.team_b_id.in_(team_ids)))
            .order_by(TournamentMatch.id.desc())
            .limit(50)
        ).all()
    )
    tournament_ids = {m.tournament_id for m in matches}
    tournaments = (
        {t.id: t.title for t in db.scalars(select(Tournament).where(Tournament.id.in_(tournament_ids))).all()}
        if tournament_ids
        else {}
    )
    team_set = set(team_ids)
    results = []
    for m in matches:
        did_win: bool | None = None
        if m.status == MatchStatus.COMPLETED and m.winner_team_id is not None:
            did_win = m.winner_team_id in team_set
        results.append(
            {
                "match_id": m.id,
                "tournament_id": m.tournament_id,
                "tournament_title": tournaments.get(m.tournament_id, ""),
                "round_number": m.round_number,
                "team_a_id": m.team_a_id,
                "team_b_id": m.team_b_id,
                "winner_team_id": m.winner_team_id,
                "status": m.status.value,
                "did_win": did_win,
            }
        )
    return results


@router.get("/my-stats")
def get_my_tournament_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team_ids = list(db.scalars(select(TeamMember.team_id).where(TeamMember.user_id == current_user.id)).all())
    if not team_ids:
        return {
            "tournaments_entered": 0,
            "matches_played": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0.0,
        }
    matches = list(
        db.scalars(
            select(TournamentMatch).where(
                or_(TournamentMatch.team_a_id.in_(team_ids), TournamentMatch.team_b_id.in_(team_ids))
            )
        ).all()
    )
    team_set = set(team_ids)
    completed = [m for m in matches if m.status == MatchStatus.COMPLETED and m.winner_team_id is not None]
    wins = sum(1 for m in completed if m.winner_team_id in team_set)
    losses = len(completed) - wins
    win_rate = round((wins / len(completed)) * 100.0, 2) if completed else 0.0
    return {
        "tournaments_entered": len({m.tournament_id for m in matches}),
        "matches_played": len(completed),
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
    }

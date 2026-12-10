import math
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.team_ext import TeamMessage
from app.models.tournament import (
    MatchStatus,
    Team,
    TeamMember,
    Tournament,
    TournamentEntry,
    TournamentFormat,
    TournamentMatch,
    TournamentStatus,
)
from app.models.user import User, UserRole
from app.services.gamification_service import award_xp

router = APIRouter(tags=["Teams & Tournaments"])


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class TeamJoinRequest(BaseModel):
    invite_code: str


class TeamOut(BaseModel):
    id: int
    name: str
    invite_code: str
    captain_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TournamentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ""
    format: TournamentFormat = TournamentFormat.SINGLE_ELIMINATION
    max_teams: int = Field(default=16, ge=2, le=64)
    xp_prize: int = Field(default=500, ge=50, le=10000)
    organization_id: int | None = None


class TournamentRegisterRequest(BaseModel):
    team_id: int


class MatchResultRequest(BaseModel):
    winner_team_id: int
    score_a: int = 0
    score_b: int = 0


class MatchOut(BaseModel):
    id: int
    round_number: int
    match_order: int
    team_a_id: int | None
    team_b_id: int | None
    winner_team_id: int | None
    score_a: int
    score_b: int
    status: MatchStatus

    model_config = {"from_attributes": True}


class TournamentOut(BaseModel):
    id: int
    title: str
    description: str
    format: TournamentFormat
    status: TournamentStatus
    max_teams: int
    xp_prize: int
    creator_id: int
    organization_id: int | None
    winner_team_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TournamentDetailOut(TournamentOut):
    entries: list[int] = Field(default_factory=list)
    matches: list[MatchOut] = Field(default_factory=list)


# --- Teams ---


@router.post("/teams", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(Team).where(Team.name == payload.name))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Team name already taken")
    team = Team(
        name=payload.name,
        invite_code=uuid.uuid4().hex[:8].upper(),
        captain_id=current_user.id,
    )
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, user_id=current_user.id))
    db.commit()
    db.refresh(team)
    return team


@router.post("/teams/join", response_model=TeamOut)
def join_team(
    payload: TeamJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.scalar(select(Team).where(Team.invite_code == payload.invite_code.strip().upper()))
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invite code")
    already = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team.id, TeamMember.user_id == current_user.id)
    )
    if not already:
        db.add(TeamMember(team_id=team.id, user_id=current_user.id))
        db.commit()
    return team


@router.get("/teams/my", response_model=list[TeamOut])
def my_teams(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.user_id == current_user.id)
        .order_by(Team.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/teams", response_model=list[TeamOut])
def list_teams(db: Session = Depends(get_db)):
    return list(db.scalars(select(Team).order_by(Team.created_at.desc())).all())


# --- Tournaments ---


@router.get("/tournaments", response_model=list[TournamentOut])
def list_tournaments(db: Session = Depends(get_db)):
    return list(db.scalars(select(Tournament).order_by(Tournament.created_at.desc())).all())


@router.post("/tournaments", response_model=TournamentOut, status_code=status.HTTP_201_CREATED)
def create_tournament(
    payload: TournamentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tournament = Tournament(
        title=payload.title,
        description=payload.description,
        format=payload.format,
        max_teams=payload.max_teams,
        xp_prize=payload.xp_prize,
        creator_id=current_user.id,
        organization_id=payload.organization_id,
    )
    db.add(tournament)
    db.commit()
    db.refresh(tournament)
    return tournament


@router.get("/tournaments/{tournament_id}", response_model=TournamentDetailOut)
def get_tournament(tournament_id: int, db: Session = Depends(get_db)):
    t = db.get(Tournament, tournament_id)
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    entries = list(
        db.scalars(
            select(TournamentEntry.team_id)
            .where(TournamentEntry.tournament_id == tournament_id)
            .order_by(TournamentEntry.seed.asc())
        ).all()
    )
    matches = list(
        db.scalars(
            select(TournamentMatch)
            .where(TournamentMatch.tournament_id == tournament_id)
            .order_by(TournamentMatch.round_number.asc(), TournamentMatch.match_order.asc())
        ).all()
    )
    return TournamentDetailOut(
        **TournamentOut.model_validate(t).model_dump(),
        entries=entries,
        matches=[MatchOut.model_validate(m) for m in matches],
    )


@router.post("/tournaments/{tournament_id}/register", status_code=status.HTTP_201_CREATED)
def register_team(
    tournament_id: int,
    payload: TournamentRegisterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.get(Tournament, tournament_id)
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    if t.status != TournamentStatus.REGISTRATION:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tournament registration is closed")

    member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == payload.team_id, TeamMember.user_id == current_user.id)
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You must be a member of the team")

    existing_entries = list(
        db.scalars(select(TournamentEntry).where(TournamentEntry.tournament_id == tournament_id)).all()
    )
    if any(e.team_id == payload.team_id for e in existing_entries):
        return {"status": "already_registered"}
    if len(existing_entries) >= t.max_teams:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tournament is full")

    entry = TournamentEntry(
        tournament_id=tournament_id,
        team_id=payload.team_id,
        seed=len(existing_entries) + 1,
    )
    db.add(entry)
    db.commit()
    return {"status": "registered", "seed": entry.seed}


@router.post("/tournaments/{tournament_id}/start", response_model=list[MatchOut])
def start_tournament(
    tournament_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.get(Tournament, tournament_id)
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    if t.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only tournament creator or admin can start")
    if t.status != TournamentStatus.REGISTRATION:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tournament already started")

    entries = list(
        db.scalars(
            select(TournamentEntry)
            .where(TournamentEntry.tournament_id == tournament_id)
            .order_by(TournamentEntry.seed.asc())
        ).all()
    )
    if len(entries) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least 2 teams required to start")

    team_ids = [e.team_id for e in entries]
    matches: list[TournamentMatch] = []

    if t.format == TournamentFormat.ROUND_ROBIN:
        order = 1
        for i in range(len(team_ids)):
            for j in range(i + 1, len(team_ids)):
                matches.append(
                    TournamentMatch(
                        tournament_id=tournament_id,
                        round_number=1,
                        match_order=order,
                        team_a_id=team_ids[i],
                        team_b_id=team_ids[j],
                    )
                )
                order += 1
    else:
        # Single elimination bracket padded to power of 2
        bracket_size = 2 ** math.ceil(math.log2(len(team_ids)))
        padded: list[int | None] = team_ids + [None] * (bracket_size - len(team_ids))
        num_rounds = int(math.log2(bracket_size))
        for r in range(1, num_rounds + 1):
            num_matches = bracket_size // (2**r)
            for m_idx in range(num_matches):
                if r == 1:
                    ta = padded[2 * m_idx]
                    tb = padded[2 * m_idx + 1]
                    if ta is not None and tb is None:
                        match = TournamentMatch(
                            tournament_id=tournament_id,
                            round_number=1,
                            match_order=m_idx + 1,
                            team_a_id=ta,
                            team_b_id=None,
                            winner_team_id=ta,
                            status=MatchStatus.COMPLETED,
                        )
                    else:
                        match = TournamentMatch(
                            tournament_id=tournament_id,
                            round_number=1,
                            match_order=m_idx + 1,
                            team_a_id=ta,
                            team_b_id=tb,
                        )
                else:
                    match = TournamentMatch(
                        tournament_id=tournament_id,
                        round_number=r,
                        match_order=m_idx + 1,
                    )
                matches.append(match)

    for m in matches:
        db.add(m)
    t.status = TournamentStatus.ACTIVE
    db.add(t)
    db.commit()
    for m in matches:
        db.refresh(m)
    return matches


@router.post("/tournaments/{tournament_id}/matches/{match_id}/result", response_model=MatchOut)
def report_match_result(
    tournament_id: int,
    match_id: int,
    payload: MatchResultRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.get(Tournament, tournament_id)
    match = db.get(TournamentMatch, match_id)
    if not t or not match or match.tournament_id != tournament_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    if t.creator_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only tournament creator or admin can report")
    if t.status != TournamentStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot report match result while tournament is '{t.status.value}'",
        )
    if match.status == MatchStatus.COMPLETED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Match result already recorded")
    if match.team_a_id is None or match.team_b_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both teams must be assigned before reporting a match result",
        )
    if payload.winner_team_id not in (match.team_a_id, match.team_b_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Winner must be one of the match teams")

    # Atomic conditional update prevents concurrent duplicate result transitions
    updated = db.execute(
        update(TournamentMatch)
        .where(
            TournamentMatch.id == match_id,
            TournamentMatch.status == MatchStatus.PENDING,
        )
        .values(
            winner_team_id=payload.winner_team_id,
            score_a=payload.score_a,
            score_b=payload.score_b,
            status=MatchStatus.COMPLETED,
        )
    )
    if (updated.rowcount or 0) == 0:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Match result already recorded")
    db.flush()
    db.refresh(match)

    if t.format == TournamentFormat.SINGLE_ELIMINATION:
        next_order = math.ceil(match.match_order / 2)
        next_match = db.scalar(
            select(TournamentMatch).where(
                TournamentMatch.tournament_id == tournament_id,
                TournamentMatch.round_number == match.round_number + 1,
                TournamentMatch.match_order == next_order,
            )
        )
        if next_match:
            if match.match_order % 2 == 1:
                next_match.team_a_id = payload.winner_team_id
            else:
                next_match.team_b_id = payload.winner_team_id
            db.add(next_match)
        else:
            # Final match completed!
            t.status = TournamentStatus.COMPLETED
            t.winner_team_id = payload.winner_team_id
            db.add(t)
            member_ids = list(
                db.scalars(select(TeamMember.user_id).where(TeamMember.team_id == payload.winner_team_id)).all()
            )
            for uid in member_ids:
                award_xp(
                    db,
                    user_id=uid,
                    amount=t.xp_prize,
                    reason=f"Won tournament: {t.title}",
                    reference_key=f"tournament:{t.id}:user:{uid}",
                )
    elif t.format == TournamentFormat.ROUND_ROBIN:
        remaining = db.scalar(
            select(TournamentMatch.id).where(
                TournamentMatch.tournament_id == tournament_id,
                TournamentMatch.status == MatchStatus.PENDING,
            )
        )
        if remaining is None:
            completed_matches = list(
                db.scalars(
                    select(TournamentMatch).where(
                        TournamentMatch.tournament_id == tournament_id,
                        TournamentMatch.status == MatchStatus.COMPLETED,
                    )
                ).all()
            )
            win_counts: dict[int, int] = {}
            for cm in completed_matches:
                if cm.winner_team_id is not None:
                    win_counts[cm.winner_team_id] = win_counts.get(cm.winner_team_id, 0) + 1
            if win_counts:
                top_team = max(win_counts.items(), key=lambda kv: kv[1])[0]
                t.status = TournamentStatus.COMPLETED
                t.winner_team_id = top_team
                db.add(t)

    db.commit()
    db.refresh(match)
    return match


class TeamMessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=1000)


@router.get("/teams/{team_id}/members")
def list_team_members(team_id: int, db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    rows = db.execute(
        select(User.id, User.username, User.level, User.xp, TeamMember.joined_at)
        .join(TeamMember, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id)
    ).all()
    return [
        {
            "user_id": r.id,
            "username": r.username,
            "level": r.level,
            "xp": r.xp,
            "is_captain": r.id == team.captain_id,
            "joined_at": r.joined_at,
        }
        for r in rows
    ]


@router.post("/teams/{team_id}/leave")
def leave_team(team_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.captain_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Captain cannot leave team")
    membership = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not a team member")
    db.delete(membership)
    db.commit()
    return {"status": "left"}


@router.get("/teams/{team_id}/messages")
def list_team_messages(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Team membership required")
    rows = db.execute(
        select(TeamMessage, User.username)
        .join(User, User.id == TeamMessage.user_id)
        .where(TeamMessage.team_id == team_id)
        .order_by(TeamMessage.created_at.desc())
        .limit(50)
    ).all()
    return [
        {"id": m.id, "user_id": m.user_id, "username": uname, "body": m.body, "created_at": m.created_at}
        for m, uname in rows
    ]


@router.post("/teams/{team_id}/messages", status_code=status.HTTP_201_CREATED)
def post_team_message(
    team_id: int,
    payload: TeamMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Team membership required")
    msg = TeamMessage(team_id=team_id, user_id=current_user.id, body=payload.body)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {"id": msg.id, "team_id": msg.team_id, "user_id": msg.user_id, "body": msg.body}


@router.get("/tournaments/{tournament_id}/standings")
def get_tournament_standings(tournament_id: int, db: Session = Depends(get_db)):
    t = db.get(Tournament, tournament_id)
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
    entries = list(
        db.scalars(select(TournamentEntry).where(TournamentEntry.tournament_id == tournament_id)).all()
    )
    matches = list(
        db.scalars(
            select(TournamentMatch).where(
                TournamentMatch.tournament_id == tournament_id,
                TournamentMatch.status == MatchStatus.COMPLETED,
            )
        ).all()
    )
    teams = {
        tm.id: tm.name
        for tm in db.scalars(select(Team).where(Team.id.in_([e.team_id for e in entries]))).all()
    } if entries else {}

    stats: dict[int, dict] = {
        e.team_id: {"team_id": e.team_id, "team_name": teams.get(e.team_id, f"Team #{e.team_id}"), "wins": 0, "losses": 0, "points": 0}
        for e in entries
    }
    for m in matches:
        if m.winner_team_id and m.winner_team_id in stats:
            stats[m.winner_team_id]["wins"] += 1
            stats[m.winner_team_id]["points"] += 3
        loser = m.team_b_id if m.winner_team_id == m.team_a_id else m.team_a_id
        if loser and loser in stats:
            stats[loser]["losses"] += 1

    return sorted(stats.values(), key=lambda x: (x["points"], x["wins"]), reverse=True)

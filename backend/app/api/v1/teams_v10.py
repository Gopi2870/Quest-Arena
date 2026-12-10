import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.notification import NotificationCategory
from app.models.team_v10 import TeamJoinRequest
from app.models.tournament import Team, TeamMember, Tournament, TournamentEntry
from app.models.user import User, UserRole
from app.services.notification_service import create_notification

router = APIRouter(prefix="/teams", tags=["Teams & Tournaments"])


class JoinRequestCreate(BaseModel):
    message: str = Field(default="", max_length=500)


class JoinRequestReview(BaseModel):
    approve: bool


@router.get("/leaderboard")
def get_team_leaderboard(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    rows = db.execute(
        select(
            Team.id,
            Team.name,
            Team.captain_id,
            func.count(TeamMember.user_id).label("member_count"),
            func.coalesce(func.sum(User.xp), 0).label("total_xp"),
        )
        .join(TeamMember, TeamMember.team_id == Team.id)
        .join(User, User.id == TeamMember.user_id)
        .group_by(Team.id, Team.name, Team.captain_id)
        .order_by(desc("total_xp"), Team.id.asc())
        .limit(limit)
    ).all()
    return [
        {
            "rank": idx,
            "team_id": r.id,
            "team_name": r.name,
            "captain_id": r.captain_id,
            "member_count": int(r.member_count),
            "total_xp": int(r.total_xp),
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.post("/{team_id}/join-requests", status_code=status.HTTP_201_CREATED)
def submit_join_request(
    team_id: int,
    payload: JoinRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")

    already_member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == current_user.id)
    )
    if already_member:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already a member of this team")

    existing = db.scalar(
        select(TeamJoinRequest).where(TeamJoinRequest.team_id == team_id, TeamJoinRequest.user_id == current_user.id)
    )
    if existing:
        if existing.status == "pending":
            return {"id": existing.id, "status": existing.status}
        existing.status = "pending"
        existing.message = payload.message.strip()
        existing.reviewed_at = None
        db.add(existing)
        db.commit()
        return {"id": existing.id, "status": existing.status}

    req = TeamJoinRequest(
        team_id=team_id,
        user_id=current_user.id,
        message=payload.message.strip(),
        status="pending",
    )
    db.add(req)
    create_notification(
        db,
        user_id=team.captain_id,
        category=NotificationCategory.TOURNAMENT_UPDATE,
        title="New Squad Join Request",
        message=f"{current_user.username} requested to join squad '{team.name}'.",
    )
    db.commit()
    db.refresh(req)
    return {"id": req.id, "team_id": req.team_id, "status": req.status}


@router.get("/{team_id}/join-requests")
def list_team_join_requests(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.captain_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team captain can view join requests")

    rows = db.execute(
        select(TeamJoinRequest, User.username, User.xp)
        .join(User, User.id == TeamJoinRequest.user_id)
        .where(TeamJoinRequest.team_id == team_id)
        .order_by(desc(TeamJoinRequest.created_at))
    ).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "username": uname,
            "xp": uxp,
            "message": r.message,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r, uname, uxp in rows
    ]


@router.post("/{team_id}/join-requests/{request_id}/review")
def review_join_request(
    team_id: int,
    request_id: int,
    payload: JoinRequestReview,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.captain_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team captain can review join requests")

    req = db.get(TeamJoinRequest, request_id)
    if not req or req.team_id != team_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Join request not found")

    req.status = "approved" if payload.approve else "rejected"
    req.reviewed_at = datetime.now(UTC)
    db.add(req)

    if payload.approve:
        already = db.scalar(
            select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == req.user_id)
        )
        if not already:
            db.add(TeamMember(team_id=team_id, user_id=req.user_id))

    create_notification(
        db,
        user_id=req.user_id,
        category=NotificationCategory.TOURNAMENT_UPDATE,
        title=f"Squad Request {req.status.title()}",
        message=f"Your request to join '{team.name}' was {req.status}.",
    )
    db.commit()
    return {"id": req.id, "status": req.status}


@router.get("/{team_id}/performance")
def get_team_performance(team_id: int, db: Session = Depends(get_db)):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")

    members = db.execute(
        select(User.id, User.username, User.xp, User.level)
        .join(TeamMember, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id)
        .order_by(desc(User.xp))
    ).all()
    tournaments_entered = len(
        list(db.scalars(select(TournamentEntry.id).where(TournamentEntry.team_id == team_id)).all())
    )
    tournaments_won = len(
        list(db.scalars(select(Tournament.id).where(Tournament.winner_team_id == team_id)).all())
    )
    total_xp = sum(m.xp for m in members)
    return {
        "team_id": team.id,
        "team_name": team.name,
        "member_count": len(members),
        "total_xp": total_xp,
        "tournaments_entered": tournaments_entered,
        "tournaments_won": tournaments_won,
        "members": [{"user_id": m.id, "username": m.username, "xp": m.xp, "level": m.level} for m in members],
    }


class TransferCaptainRequest(BaseModel):
    new_captain_user_id: int


def _require_team_captain(db: Session, team_id: int, user: User) -> Team:
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if team.captain_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only team captain can perform this action")
    return team


@router.post("/{team_id}/regenerate-invite")
def regenerate_team_invite(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = _require_team_captain(db, team_id, current_user)
    team.invite_code = f"TEAM-{secrets.token_hex(4).upper()}"
    db.add(team)
    db.commit()
    db.refresh(team)
    return {"team_id": team.id, "invite_code": team.invite_code}


@router.post("/{team_id}/transfer-captain")
def transfer_team_captain(
    team_id: int,
    payload: TransferCaptainRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = _require_team_captain(db, team_id, current_user)
    member = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == payload.new_captain_user_id)
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New captain must be a team member")
    team.captain_id = payload.new_captain_user_id
    db.add(team)
    db.commit()
    return {"team_id": team.id, "captain_id": team.captain_id}


@router.delete("/{team_id}/members/{member_user_id}")
def remove_or_leave_team_member(
    team_id: int,
    member_user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if (
        current_user.id != member_user_id
        and team.captain_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to remove this member")
    if member_user_id == team.captain_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfer captaincy before leaving or removing the captain",
        )
    membership = db.scalar(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == member_user_id)
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team membership not found")
    db.delete(membership)
    db.commit()
    return {"status": "removed", "team_id": team_id, "user_id": member_user_id}


@router.get("/directory")
def search_team_directory(
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = (
        select(
            Team.id,
            Team.name,
            Team.captain_id,
            Team.created_at,
            func.count(TeamMember.user_id).label("member_count"),
        )
        .outerjoin(TeamMember, TeamMember.team_id == Team.id)
        .group_by(Team.id, Team.name, Team.captain_id, Team.created_at)
    )
    if q.strip():
        stmt = stmt.where(Team.name.ilike(f"%{q.strip()}%"))
    rows = db.execute(stmt.order_by(Team.name.asc()).offset(offset).limit(limit)).all()
    return [
        {
            "team_id": r.id,
            "name": r.name,
            "captain_id": r.captain_id,
            "member_count": int(r.member_count),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/my-requests")
def get_my_join_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(TeamJoinRequest, Team.name)
        .join(Team, Team.id == TeamJoinRequest.team_id)
        .where(TeamJoinRequest.user_id == current_user.id)
        .order_by(TeamJoinRequest.id.desc())
    ).all()
    return [
        {
            "id": req.id,
            "team_id": req.team_id,
            "team_name": team_name,
            "status": req.status,
            "message": req.message,
            "created_at": req.created_at.isoformat(),
            "reviewed_at": req.reviewed_at.isoformat() if req.reviewed_at else None,
        }
        for req, team_name in rows
    ]


@router.delete("/{team_id}/join-requests/my")
def withdraw_my_join_request(
    team_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.scalar(
        select(TeamJoinRequest).where(TeamJoinRequest.team_id == team_id, TeamJoinRequest.user_id == current_user.id)
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Join request not found")
    if req.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending join requests can be withdrawn")
    db.delete(req)
    db.commit()
    return {"status": "withdrawn", "team_id": team_id}

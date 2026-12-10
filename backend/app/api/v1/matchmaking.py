import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.matchmaking import MatchmakingStatus, MatchmakingTicket, PlayerRating
from app.models.user import User
from app.services.elo_service import get_or_create_rating, update_elo_ratings

router = APIRouter(prefix="/matchmaking", tags=["Matchmaking & Elo"])


class QueueRequest(BaseModel):
    category: str = "quiz"


class MatchReportRequest(BaseModel):
    opponent_id: int
    won: bool


@router.post("/queue")
def join_matchmaking_queue(
    payload: QueueRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rating = get_or_create_rating(db, current_user.id)

    # Check if another player is already queued in the same category
    opponent_ticket = db.scalar(
        select(MatchmakingTicket).where(
            MatchmakingTicket.category == payload.category,
            MatchmakingTicket.status == MatchmakingStatus.QUEUED,
            MatchmakingTicket.user_id != current_user.id,
        )
    )
    if opponent_ticket:
        room_code = f"DUEL-{uuid.uuid4().hex[:6].upper()}"
        opponent_ticket.status = MatchmakingStatus.MATCHED
        opponent_ticket.matched_room_code = room_code
        db.add(opponent_ticket)

        my_ticket = MatchmakingTicket(
            user_id=current_user.id,
            category=payload.category,
            elo_snapshot=rating.elo,
            status=MatchmakingStatus.MATCHED,
            matched_room_code=room_code,
        )
        db.add(my_ticket)
        db.commit()
        return {"status": "matched", "room_code": room_code, "opponent_user_id": opponent_ticket.user_id}

    existing = db.scalar(
        select(MatchmakingTicket).where(
            MatchmakingTicket.user_id == current_user.id,
            MatchmakingTicket.status == MatchmakingStatus.QUEUED,
        )
    )
    if existing:
        return {"status": "queued", "ticket_id": existing.id}

    ticket = MatchmakingTicket(
        user_id=current_user.id,
        category=payload.category,
        elo_snapshot=rating.elo,
        status=MatchmakingStatus.QUEUED,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return {"status": "queued", "ticket_id": ticket.id}


@router.delete("/queue")
def cancel_matchmaking_queue(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tickets = list(
        db.scalars(
            select(MatchmakingTicket).where(
                MatchmakingTicket.user_id == current_user.id,
                MatchmakingTicket.status == MatchmakingStatus.QUEUED,
            )
        ).all()
    )
    for t in tickets:
        t.status = MatchmakingStatus.CANCELED
        db.add(t)
    db.commit()
    return {"canceled": len(tickets)}


@router.get("/elo-leaderboard")
def get_elo_leaderboard(limit: int = Query(default=25, ge=1, le=100), db: Session = Depends(get_db)):
    rows = db.execute(
        select(PlayerRating, User.username)
        .join(User, User.id == PlayerRating.user_id)
        .order_by(PlayerRating.elo.desc())
        .limit(limit)
    ).all()
    return [
        {
            "rank": idx,
            "user_id": r.user_id,
            "username": uname,
            "elo": r.elo,
            "wins": r.wins,
            "losses": r.losses,
        }
        for idx, (r, uname) in enumerate(rows, start=1)
    ]


@router.post("/duel-result")
def record_duel_result(
    payload: MatchReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.opponent_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot duel yourself")
    winner_id = current_user.id if payload.won else payload.opponent_id
    loser_id = payload.opponent_id if payload.won else current_user.id
    w_elo, l_elo = update_elo_ratings(db, winner_id, loser_id)
    db.commit()
    return {"winner_id": winner_id, "winner_elo": w_elo, "loser_id": loser_id, "loser_elo": l_elo}


@router.get("/history/my")
def get_my_matchmaking_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rating = get_or_create_rating(db, current_user.id)
    tickets = list(
        db.scalars(
            select(MatchmakingTicket)
            .where(MatchmakingTicket.user_id == current_user.id)
            .order_by(MatchmakingTicket.id.desc())
            .limit(20)
        ).all()
    )
    return {
        "elo": rating.elo,
        "wins": rating.wins,
        "losses": rating.losses,
        "tickets": [
            {
                "id": t.id,
                "category": t.category,
                "elo_snapshot": t.elo_snapshot,
                "status": t.status.value,
                "matched_room_code": t.matched_room_code,
            }
            for t in tickets
        ],
    }


@router.get("/stats")
def get_matchmaking_stats(db: Session = Depends(get_db)):
    queued_players = int(
        db.scalar(select(func.count(MatchmakingTicket.id)).where(MatchmakingTicket.status == MatchmakingStatus.QUEUED))
        or 0
    )
    matched_tickets = int(
        db.scalar(select(func.count(MatchmakingTicket.id)).where(MatchmakingTicket.status == MatchmakingStatus.MATCHED))
        or 0
    )
    cat_rows = db.execute(
        select(MatchmakingTicket.category, func.count(MatchmakingTicket.id))
        .where(MatchmakingTicket.status == MatchmakingStatus.QUEUED)
        .group_by(MatchmakingTicket.category)
    ).all()
    total_rated = int(db.scalar(select(func.count(PlayerRating.id))) or 0)
    avg_elo = db.scalar(select(func.avg(PlayerRating.elo)))
    return {
        "queued_players": queued_players,
        "matched_tickets": matched_tickets,
        "by_category_queued": {cat: int(cnt) for cat, cnt in cat_rows},
        "total_rated_players": total_rated,
        "average_elo": round(float(avg_elo), 2) if avg_elo is not None else 1200.0,
    }


@router.get("/rating/me")
def get_my_elo_rating(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rating = get_or_create_rating(db, current_user.id)
    db.commit()
    higher_count = int(
        db.scalar(select(func.count(PlayerRating.id)).where(PlayerRating.elo > rating.elo)) or 0
    )
    total_games = rating.wins + rating.losses
    win_rate = round((rating.wins / total_games) * 100.0, 2) if total_games > 0 else 0.0
    return {
        "user_id": current_user.id,
        "elo": rating.elo,
        "wins": rating.wins,
        "losses": rating.losses,
        "win_rate": win_rate,
        "rank": higher_count + 1,
    }

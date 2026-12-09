from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.matchmaking import PlayerRating


def get_or_create_rating(db: Session, user_id: int) -> PlayerRating:
    rating = db.scalar(select(PlayerRating).where(PlayerRating.user_id == user_id))
    if not rating:
        rating = PlayerRating(user_id=user_id, elo=1200)
        db.add(rating)
        db.flush()
    return rating


def update_elo_ratings(db: Session, winner_id: int, loser_id: int, k_factor: int = 32) -> tuple[int, int]:
    """Apply standard Elo rating update after a 1v1 match."""
    winner = get_or_create_rating(db, winner_id)
    loser = get_or_create_rating(db, loser_id)

    expected_win = 1.0 / (1.0 + 10.0 ** ((loser.elo - winner.elo) / 400.0))
    expected_lose = 1.0 - expected_win

    winner.elo = max(100, round(winner.elo + k_factor * (1.0 - expected_win)))
    loser.elo = max(100, round(loser.elo + k_factor * (0.0 - expected_lose)))
    winner.wins += 1
    loser.losses += 1

    db.add(winner)
    db.add(loser)
    db.flush()
    return winner.elo, loser.elo

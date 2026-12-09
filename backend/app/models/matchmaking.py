import enum
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MatchmakingStatus(str, enum.Enum):
    QUEUED = "queued"
    MATCHED = "matched"
    CANCELED = "canceled"


class PlayerRating(Base):
    """Per-user Elo rating for 1v1 live arena duels."""

    __tablename__ = "player_ratings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    elo: Mapped[int] = mapped_column(Integer, default=1200, nullable=False, index=True)
    wins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class MatchmakingTicket(Base):
    """Queue ticket for pairing two players into a live WebSocket arena room."""

    __tablename__ = "matchmaking_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), default="quiz", nullable=False)
    elo_snapshot: Mapped[int] = mapped_column(Integer, default=1200, nullable=False)
    status: Mapped[MatchmakingStatus] = mapped_column(
        Enum(MatchmakingStatus, values_callable=lambda x: [e.value for e in x]),
        default=MatchmakingStatus.QUEUED,
        nullable=False,
        index=True,
    )
    matched_room_code: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

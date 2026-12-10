from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SolutionVote(Base):
    __tablename__ = "solution_votes"
    __table_args__ = (UniqueConstraint("solution_id", "user_id", name="uq_solution_vote_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solution_id: Mapped[int] = mapped_column(ForeignKey("shared_solutions.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PortfolioProfile(Base):
    """User-configurable public/private portfolio settings and GitHub link."""

    __tablename__ = "portfolio_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    headline: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    github_username: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    website_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

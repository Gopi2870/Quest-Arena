from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.challenge import ChallengeCategory, ChallengeDifficulty


class ChallengeTemplate(Base):
    """Reusable challenge blueprint for rapid organizer authoring."""

    __tablename__ = "challenge_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[ChallengeCategory] = mapped_column(
        Enum(ChallengeCategory, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )
    difficulty: Mapped[ChallengeDifficulty] = mapped_column(
        Enum(ChallengeDifficulty, values_callable=lambda x: [e.value for e in x]),
        default=ChallengeDifficulty.MEDIUM,
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_rules: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    max_xp: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class ChallengeVersion(Base):
    """Immutable version snapshot of a challenge's rules and configuration."""

    __tablename__ = "challenge_versions"
    __table_args__ = (UniqueConstraint("challenge_id", "version_number", name="uq_challenge_version_num"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    rules: Mapped[str] = mapped_column(Text, default="", nullable=False)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    change_summary: Mapped[str] = mapped_column(String(255), default="Initial snapshot", nullable=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class ChallengePrerequisite(Base):
    """Prerequisite challenge completion requirement before participation."""

    __tablename__ = "challenge_prerequisites"
    __table_args__ = (
        UniqueConstraint("challenge_id", "prerequisite_challenge_id", name="uq_challenge_prerequisite"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenge_id: Mapped[int] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prerequisite_challenge_id: Mapped[int] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    min_score: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

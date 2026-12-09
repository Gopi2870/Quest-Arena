"""seasons and shared solutions

Revision ID: 0017_seasons_solutions
Revises: 0016_match_qbank
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0017_seasons_solutions"
down_revision: Union[str, None] = "0016_match_qbank"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "seasons",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=140), nullable=False),
        sa.Column("xp_multiplier", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_seasons_id"), "seasons", ["id"], unique=False)
    op.create_index(op.f("ix_seasons_slug"), "seasons", ["slug"], unique=True)

    op.create_table(
        "season_standings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("season_xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rank_tier", sa.String(length=32), nullable=False, server_default="Bronze"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["season_id"], ["seasons.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("season_id", "user_id", name="uq_season_user"),
    )
    op.create_index(op.f("ix_season_standings_id"), "season_standings", ["id"], unique=False)
    op.create_index(op.f("ix_season_standings_season_id"), "season_standings", ["season_id"], unique=False)
    op.create_index(op.f("ix_season_standings_user_id"), "season_standings", ["user_id"], unique=False)

    op.create_table(
        "shared_solutions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("language", sa.String(length=32), nullable=False, server_default="python"),
        sa.Column("code_or_notes", sa.Text(), nullable=False),
        sa.Column("complexity_notes", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("upvotes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_shared_solutions_author_id"), "shared_solutions", ["author_id"], unique=False)
    op.create_index(op.f("ix_shared_solutions_challenge_id"), "shared_solutions", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_shared_solutions_id"), "shared_solutions", ["id"], unique=False)


def downgrade() -> None:
    op.drop_table("shared_solutions")
    op.drop_table("season_standings")
    op.drop_table("seasons")

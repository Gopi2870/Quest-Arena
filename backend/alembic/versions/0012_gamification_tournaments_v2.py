"""gamification and tournaments v2

Revision ID: 0012_gamif_tourn_v2
Revises: 0011_advanced_ai_ml
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0012_gamif_tourn_v2"
down_revision: Union[str, None] = "0011_advanced_ai_ml"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "team_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("team_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_team_messages_id"), "team_messages", ["id"], unique=False)
    op.create_index(op.f("ix_team_messages_team_id"), "team_messages", ["team_id"], unique=False)
    op.create_index(op.f("ix_team_messages_user_id"), "team_messages", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("team_messages")

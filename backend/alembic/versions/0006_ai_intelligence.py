"""ai intelligence logs

Revision ID: 0006_ai_intelligence
Revises: 0005_tournaments
Create Date: 2026-12-08
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_ai_intelligence"
down_revision: Union[str, None] = "0005_tournaments"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_interaction_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("prompt_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("response_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_interaction_logs_action"), "ai_interaction_logs", ["action"], unique=False)
    op.create_index(op.f("ix_ai_interaction_logs_id"), "ai_interaction_logs", ["id"], unique=False)
    op.create_index(op.f("ix_ai_interaction_logs_user_id"), "ai_interaction_logs", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("ai_interaction_logs")

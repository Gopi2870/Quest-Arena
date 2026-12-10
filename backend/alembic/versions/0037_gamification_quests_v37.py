"""daily, weekly, and seasonal quests with idempotent claims

Revision ID: 0037_gamification_quests_v37
Revises: 0036_deep_backend_v31
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0037_gamification_quests_v37"
down_revision = "0036_deep_backend_v31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quest_definitions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=80), nullable=False, unique=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("cadence", sa.String(length=24), nullable=False, server_default="daily"),
        sa.Column("target_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quest_definitions_cadence", "quest_definitions", ["cadence"])

    op.create_table(
        "user_quest_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quest_id", sa.Integer(), sa.ForeignKey("quest_definitions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_key", sa.String(length=32), nullable=False),
        sa.Column("progress_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("claimed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "quest_id", "period_key", name="uq_user_quest_period"),
    )
    op.create_index("ix_user_quest_progress_user_id", "user_quest_progress", ["user_id"])
    op.create_index("ix_user_quest_progress_quest_id", "user_quest_progress", ["quest_id"])


def downgrade() -> None:
    op.drop_table("user_quest_progress")
    op.drop_table("quest_definitions")

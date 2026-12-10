"""mentorship session goals and milestones

Revision ID: 0041_mentorship_goals_pr25
Revises: 0040_arena_telemetry_pr21
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0041_mentorship_goals_pr25"
down_revision = "0040_arena_telemetry_pr21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mentorship_goals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "session_id",
            sa.Integer(),
            sa.ForeignKey("mentorship_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("completed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_mentorship_goals_session_id", "mentorship_goals", ["session_id"])


def downgrade() -> None:
    op.drop_index("ix_mentorship_goals_session_id", table_name="mentorship_goals")
    op.drop_table("mentorship_goals")

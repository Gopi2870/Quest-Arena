"""study room shared tasks and pomodoro timers

Revision ID: 0042_study_room_tasks_pr26
Revises: 0041_mentorship_goals_pr25
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0042_study_room_tasks_pr26"
down_revision = "0041_mentorship_goals_pr25"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_room_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("study_rooms.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_study_room_tasks_room_id", "study_room_tasks", ["room_id"])

    op.create_table(
        "study_room_timers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "room_id",
            sa.Integer(),
            sa.ForeignKey("study_rooms.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("phase", sa.String(length=20), nullable=False, server_default="focus"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="25"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("study_room_timers")
    op.drop_index("ix_study_room_tasks_room_id", table_name="study_room_tasks")
    op.drop_table("study_room_tasks")

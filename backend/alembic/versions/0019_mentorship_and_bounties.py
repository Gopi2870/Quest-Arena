"""mentorship profiles and sessions

Revision ID: 0019_mentorship
Revises: 0018_study_rooms
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0019_mentorship"
down_revision: Union[str, None] = "0018_study_rooms"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mentor_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("headline", sa.String(length=160), nullable=False),
        sa.Column("specialties", sa.JSON(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("sessions_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(op.f("ix_mentor_profiles_id"), "mentor_profiles", ["id"], unique=False)
    op.create_index(op.f("ix_mentor_profiles_user_id"), "mentor_profiles", ["user_id"], unique=True)

    op.create_table(
        "mentorship_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("mentor_user_id", sa.Integer(), nullable=False),
        sa.Column("mentee_user_id", sa.Integer(), nullable=False),
        sa.Column("topic", sa.String(length=200), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "status",
            sa.Enum("requested", "accepted", "completed", name="mentorshipstatus"),
            nullable=False,
            server_default="requested",
        ),
        sa.Column("xp_bounty", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["mentee_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["mentor_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mentorship_sessions_id"), "mentorship_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_mentorship_sessions_mentee_user_id"), "mentorship_sessions", ["mentee_user_id"], unique=False)
    op.create_index(op.f("ix_mentorship_sessions_mentor_user_id"), "mentorship_sessions", ["mentor_user_id"], unique=False)


def downgrade() -> None:
    op.drop_table("mentorship_sessions")
    op.drop_table("mentor_profiles")

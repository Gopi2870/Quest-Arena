"""study rooms and shared notes

Revision ID: 0018_study_rooms
Revises: 0017_seasons_solutions
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0018_study_rooms"
down_revision: Union[str, None] = "0017_seasons_solutions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "study_rooms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("invite_code", sa.String(length=32), nullable=False),
        sa.Column("host_id", sa.Integer(), nullable=False),
        sa.Column("max_participants", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["host_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_study_rooms_id"), "study_rooms", ["id"], unique=False)
    op.create_index(op.f("ix_study_rooms_invite_code"), "study_rooms", ["invite_code"], unique=True)
    op.create_index(op.f("ix_study_rooms_topic"), "study_rooms", ["topic"], unique=False)

    op.create_table(
        "study_room_participants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("room_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["room_id"], ["study_rooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "user_id", name="uq_study_room_participant"),
    )
    op.create_index(op.f("ix_study_room_participants_id"), "study_room_participants", ["id"], unique=False)
    op.create_index(op.f("ix_study_room_participants_room_id"), "study_room_participants", ["room_id"], unique=False)
    op.create_index(op.f("ix_study_room_participants_user_id"), "study_room_participants", ["user_id"], unique=False)

    op.create_table(
        "study_room_notes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("room_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["room_id"], ["study_rooms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_study_room_notes_id"), "study_room_notes", ["id"], unique=False)
    op.create_index(op.f("ix_study_room_notes_room_id"), "study_room_notes", ["room_id"], unique=False)


def downgrade() -> None:
    op.drop_table("study_room_notes")
    op.drop_table("study_room_participants")
    op.drop_table("study_rooms")

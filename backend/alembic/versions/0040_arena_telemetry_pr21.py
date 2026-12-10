"""arena match telemetry events for live rooms

Revision ID: 0040_arena_telemetry_pr21
Revises: 0039_quiz_sessions_pr14
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0040_arena_telemetry_pr21"
down_revision = "0039_quiz_sessions_pr14"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "arena_match_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_code", sa.String(length=40), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("actor_username", sa.String(length=80), nullable=False, server_default="system"),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_arena_match_events_room_code", "arena_match_events", ["room_code"])


def downgrade() -> None:
    op.drop_index("ix_arena_match_events_room_code", table_name="arena_match_events")
    op.drop_table("arena_match_events")

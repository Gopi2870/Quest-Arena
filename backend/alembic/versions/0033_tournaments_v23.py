"""tournament divisions, match schedules, and match disputes

Revision ID: 0033_tournaments_v23
Revises: 0032_ai_engine_v21
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0033_tournaments_v23"
down_revision = "0032_ai_engine_v21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tournament_divisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tournament_id", sa.Integer(), sa.ForeignKey("tournaments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("min_elo", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_elo", sa.Integer(), nullable=False, server_default="3000"),
        sa.Column("max_teams", sa.Integer(), nullable=False, server_default="16"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tournament_divisions_tournament_id", "tournament_divisions", ["tournament_id"])

    op.create_table(
        "match_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("tournament_matches.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("arena_room", sa.String(length=80), nullable=False, server_default="main-stage"),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "match_disputes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tournament_id", sa.Integer(), sa.ForeignKey("tournaments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("tournament_matches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raised_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence_url", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("resolved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_match_disputes_tournament_id", "match_disputes", ["tournament_id"])
    op.create_index("ix_match_disputes_match_id", "match_disputes", ["match_id"])
    op.create_index("ix_match_disputes_status", "match_disputes", ["status"])


def downgrade() -> None:
    op.drop_table("match_disputes")
    op.drop_table("match_schedules")
    op.drop_table("tournament_divisions")

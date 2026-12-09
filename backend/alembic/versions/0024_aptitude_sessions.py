"""aptitude practice sessions

Revision ID: 0024_aptitude_sessions
Revises: 0023_challenge_v3
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0024_aptitude_sessions"
down_revision = "0023_challenge_v3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "aptitude_practice_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=48), nullable=False),
        sa.Column("difficulty", sa.String(length=24), nullable=False, server_default="medium"),
        sa.Column("questions_snapshot", sa.JSON(), nullable=False),
        sa.Column("answers_submitted", sa.JSON(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="in_progress"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_aptitude_practice_sessions_user_id", "aptitude_practice_sessions", ["user_id"])
    op.create_index("ix_aptitude_practice_sessions_domain", "aptitude_practice_sessions", ["domain"])
    op.create_index("ix_aptitude_practice_sessions_status", "aptitude_practice_sessions", ["status"])


def downgrade() -> None:
    op.drop_index("ix_aptitude_practice_sessions_status", table_name="aptitude_practice_sessions")
    op.drop_index("ix_aptitude_practice_sessions_domain", table_name="aptitude_practice_sessions")
    op.drop_index("ix_aptitude_practice_sessions_user_id", table_name="aptitude_practice_sessions")
    op.drop_table("aptitude_practice_sessions")

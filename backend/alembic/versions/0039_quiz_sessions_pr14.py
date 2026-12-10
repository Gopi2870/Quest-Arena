"""timed quiz sessions with randomization and answer recovery

Revision ID: 0039_quiz_sessions_pr14
Revises: 0038_ai_quotas_and_rubrics_v34
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0039_quiz_sessions_pr14"
down_revision = "0038_ai_quotas_and_rubrics_v34"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quiz_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("challenge_id", sa.Integer(), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_order", sa.JSON(), nullable=False),
        sa.Column("saved_answers", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="in_progress"),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("passed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_quiz_sessions_challenge_id", "quiz_sessions", ["challenge_id"])
    op.create_index("ix_quiz_sessions_user_id", "quiz_sessions", ["user_id"])
    op.create_index("ix_quiz_sessions_status", "quiz_sessions", ["status"])


def downgrade() -> None:
    op.drop_table("quiz_sessions")

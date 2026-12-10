"""ai usage quotas, design rubric templates, and assessment schedule windows

Revision ID: 0038_ai_quotas_and_rubrics_v34
Revises: 0037_gamification_quests_v37
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0038_ai_quotas_and_rubrics_v34"
down_revision = "0037_gamification_quests_v37"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "design_rubric_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("criteria", sa.JSON(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "assessment_schedule_windows",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("challenge_id", sa.Integer(), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("opens_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("max_duration_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("allow_late_submission", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ai_usage_quotas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("daily_limit", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("used_today", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quota_date", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_usage_quotas")
    op.drop_table("assessment_schedule_windows")
    op.drop_table("design_rubric_templates")

"""ai engine governance, drafts, model configs, and evaluation cases

Revision ID: 0032_ai_engine_v21
Revises: 0031_direct_messages_reminders
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0032_ai_engine_v21"
down_revision = "0031_direct_messages_reminders"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_generated_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draft_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("topic", sa.String(length=120), nullable=False),
        sa.Column("difficulty", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("validation_notes", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending_review"),
        sa.Column("review_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "published_challenge_id",
            sa.Integer(),
            sa.ForeignKey("challenges.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ai_generated_drafts_draft_type", "ai_generated_drafts", ["draft_type"])
    op.create_index("ix_ai_generated_drafts_status", "ai_generated_drafts", ["status"])
    op.create_index("ix_ai_generated_drafts_created_by_id", "ai_generated_drafts", ["created_by_id"])

    op.create_table(
        "ai_model_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("model_id", sa.String(length=120), nullable=False, unique=True),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("max_tokens", sa.Integer(), nullable=False, server_default="2048"),
        sa.Column("temperature", sa.Float(), nullable=False, server_default="0.3"),
        sa.Column("cost_per_1k_input_usd", sa.Float(), nullable=False, server_default="0"),
        sa.Column("cost_per_1k_output_usd", sa.Float(), nullable=False, server_default="0"),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_model_configs_provider_name", "ai_model_configs", ["provider_name"])

    op.create_table(
        "ai_evaluation_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("task_type", sa.String(length=64), nullable=False),
        sa.Column("input_prompt", sa.Text(), nullable=False),
        sa.Column("expected_keywords", sa.JSON(), nullable=False),
        sa.Column("last_score", sa.Float(), nullable=True),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_evaluation_cases_task_type", "ai_evaluation_cases", ["task_type"])


def downgrade() -> None:
    op.drop_table("ai_evaluation_cases")
    op.drop_table("ai_model_configs")
    op.drop_table("ai_generated_drafts")

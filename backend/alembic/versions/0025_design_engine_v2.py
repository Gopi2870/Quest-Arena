"""design submission assets, evaluator assignments, and revision requests

Revision ID: 0025_design_engine_v2
Revises: 0024_aptitude_sessions
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0025_design_engine_v2"
down_revision = "0024_aptitude_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "design_submission_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("asset_url", sa.String(length=500), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("submission_id", "version_number", name="uq_design_asset_version"),
    )
    op.create_index("ix_design_submission_assets_submission_id", "design_submission_assets", ["submission_id"])

    op.create_table(
        "design_evaluator_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evaluator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="assigned"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("submission_id", "evaluator_id", name="uq_design_evaluator_assignment"),
    )
    op.create_index("ix_design_evaluator_assignments_submission_id", "design_evaluator_assignments", ["submission_id"])
    op.create_index("ix_design_evaluator_assignments_evaluator_id", "design_evaluator_assignments", ["evaluator_id"])

    op.create_table(
        "design_revision_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("checklist", sa.JSON(), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_design_revision_requests_submission_id", "design_revision_requests", ["submission_id"])


def downgrade() -> None:
    op.drop_index("ix_design_revision_requests_submission_id", table_name="design_revision_requests")
    op.drop_table("design_revision_requests")
    op.drop_index("ix_design_evaluator_assignments_evaluator_id", table_name="design_evaluator_assignments")
    op.drop_index("ix_design_evaluator_assignments_submission_id", table_name="design_evaluator_assignments")
    op.drop_table("design_evaluator_assignments")
    op.drop_index("ix_design_submission_assets_submission_id", table_name="design_submission_assets")
    op.drop_table("design_submission_assets")

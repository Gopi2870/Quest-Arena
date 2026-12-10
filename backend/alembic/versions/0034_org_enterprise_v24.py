"""organization assessment campaigns, tenant config, and org audit logs

Revision ID: 0034_org_enterprise_v24
Revises: 0033_tournaments_v23
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0034_org_enterprise_v24"
down_revision = "0033_tournaments_v23"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assessment_campaigns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("challenge_ids", sa.JSON(), nullable=False),
        sa.Column("cohort_id", sa.Integer(), sa.ForeignKey("organization_cohorts.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_assessment_campaigns_organization_id", "assessment_campaigns", ["organization_id"])
    op.create_index("ix_assessment_campaigns_status", "assessment_campaigns", ["status"])

    op.create_table(
        "organization_tenant_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("max_members", sa.Integer(), nullable=False, server_default="250"),
        sa.Column("allow_public_profile_export", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sso_domain", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("custom_branding", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "organization_audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False, server_default="organization"),
        sa.Column("target_id", sa.Integer(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_organization_audit_logs_organization_id", "organization_audit_logs", ["organization_id"])
    op.create_index("ix_organization_audit_logs_action", "organization_audit_logs", ["action"])


def downgrade() -> None:
    op.drop_table("organization_audit_logs")
    op.drop_table("organization_tenant_configs")
    op.drop_table("assessment_campaigns")

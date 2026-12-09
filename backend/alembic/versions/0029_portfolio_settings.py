"""portfolio profile settings and github integration

Revision ID: 0029_portfolio_settings
Revises: 0028_org_departments_invites
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0029_portfolio_settings"
down_revision = "0028_org_departments_invites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "portfolio_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("headline", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("github_username", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("website_url", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("portfolio_profiles")

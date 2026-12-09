"""challenge templates, versions, and prerequisites

Revision ID: 0023_challenge_v3
Revises: 0022_auth_identity_v2
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0023_challenge_v3"
down_revision = "0022_auth_identity_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "challenge_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("difficulty", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("default_rules", sa.Text(), nullable=False, server_default=""),
        sa.Column("default_config", sa.JSON(), nullable=False),
        sa.Column("max_xp", sa.Integer(), nullable=False, server_default="150"),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_challenge_templates_category", "challenge_templates", ["category"])
    op.create_index("ix_challenge_templates_created_by", "challenge_templates", ["created_by"])

    op.create_table(
        "challenge_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("challenge_id", sa.Integer(), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("rules", sa.Text(), nullable=False, server_default=""),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("change_summary", sa.String(length=255), nullable=False, server_default="Initial snapshot"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("challenge_id", "version_number", name="uq_challenge_version_num"),
    )
    op.create_index("ix_challenge_versions_challenge_id", "challenge_versions", ["challenge_id"])

    op.create_table(
        "challenge_prerequisites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("challenge_id", sa.Integer(), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "prerequisite_challenge_id",
            sa.Integer(),
            sa.ForeignKey("challenges.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("min_score", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("challenge_id", "prerequisite_challenge_id", name="uq_challenge_prerequisite"),
    )
    op.create_index("ix_challenge_prerequisites_challenge_id", "challenge_prerequisites", ["challenge_id"])


def downgrade() -> None:
    op.drop_index("ix_challenge_prerequisites_challenge_id", table_name="challenge_prerequisites")
    op.drop_table("challenge_prerequisites")
    op.drop_index("ix_challenge_versions_challenge_id", table_name="challenge_versions")
    op.drop_table("challenge_versions")
    op.drop_index("ix_challenge_templates_created_by", table_name="challenge_templates")
    op.drop_index("ix_challenge_templates_category", table_name="challenge_templates")
    op.drop_table("challenge_templates")

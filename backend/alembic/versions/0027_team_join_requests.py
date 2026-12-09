"""team join requests

Revision ID: 0027_team_join_requests
Revises: 0026_gamification_rewards_v2
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0027_team_join_requests"
down_revision = "0026_gamification_rewards_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "team_join_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("team_id", "user_id", name="uq_team_join_request"),
    )
    op.create_index("ix_team_join_requests_team_id", "team_join_requests", ["team_id"])
    op.create_index("ix_team_join_requests_user_id", "team_join_requests", ["user_id"])
    op.create_index("ix_team_join_requests_status", "team_join_requests", ["status"])


def downgrade() -> None:
    op.drop_index("ix_team_join_requests_status", table_name="team_join_requests")
    op.drop_index("ix_team_join_requests_user_id", table_name="team_join_requests")
    op.drop_index("ix_team_join_requests_team_id", table_name="team_join_requests")
    op.drop_table("team_join_requests")

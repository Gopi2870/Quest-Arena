"""composite performance indexes for hot query paths

Revision ID: 0035_perf_indexes_v27
Revises: 0034_org_enterprise_v24
Create Date: 2026-12-10
"""

from alembic import op

revision = "0035_perf_indexes_v27"
down_revision = "0034_org_enterprise_v24"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_submissions_challenge_user", "submissions", ["challenge_id", "user_id"])
    op.create_index("ix_submissions_user_submitted", "submissions", ["user_id", "submitted_at"])
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "is_read"])
    op.create_index("ix_xp_transactions_user_created", "xp_transactions", ["user_id", "created_at"])
    op.create_index("ix_users_xp", "users", ["xp"])


def downgrade() -> None:
    op.drop_index("ix_users_xp", table_name="users")
    op.drop_index("ix_xp_transactions_user_created", table_name="xp_transactions")
    op.drop_index("ix_notifications_user_read", table_name="notifications")
    op.drop_index("ix_submissions_user_submitted", table_name="submissions")
    op.drop_index("ix_submissions_challenge_user", table_name="submissions")

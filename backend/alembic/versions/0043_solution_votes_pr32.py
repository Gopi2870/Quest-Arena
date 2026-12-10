"""editorial solution per-user vote deduplication

Revision ID: 0043_solution_votes_pr32
Revises: 0042_study_room_tasks_pr26
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0043_solution_votes_pr32"
down_revision = "0042_study_room_tasks_pr26"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "solution_votes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "solution_id",
            sa.Integer(),
            sa.ForeignKey("shared_solutions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("solution_id", "user_id", name="uq_solution_vote_user"),
    )


def downgrade() -> None:
    op.drop_table("solution_votes")

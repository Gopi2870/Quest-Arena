"""design reviews

Revision ID: 0003_design_reviews
Revises: 0002_challenges
Create Date: 2026-12-08
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_design_reviews"
down_revision: Union[str, None] = "0002_challenges"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "design_reviews",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), nullable=False),
        sa.Column("rubric_scores", sa.JSON(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("comments", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["submission_id"], ["submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_design_reviews_id"), "design_reviews", ["id"], unique=False)
    op.create_index(op.f("ix_design_reviews_reviewer_id"), "design_reviews", ["reviewer_id"], unique=False)
    op.create_index(op.f("ix_design_reviews_submission_id"), "design_reviews", ["submission_id"], unique=False)


def downgrade() -> None:
    op.drop_table("design_reviews")

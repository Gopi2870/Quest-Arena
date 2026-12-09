"""challenges and assessments v2

Revision ID: 0010_challenges_v2
Revises: 0009_audit_notif_auth_ext
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0010_challenges_v2"
down_revision: Union[str, None] = "0009_audit_notif_auth_ext"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "challenge_bookmarks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_bookmark"),
    )
    op.create_index(op.f("ix_challenge_bookmarks_challenge_id"), "challenge_bookmarks", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_challenge_bookmarks_id"), "challenge_bookmarks", ["id"], unique=False)
    op.create_index(op.f("ix_challenge_bookmarks_user_id"), "challenge_bookmarks", ["user_id"], unique=False)

    op.create_table(
        "challenge_comments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("upvotes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_id"], ["challenge_comments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_challenge_comments_challenge_id"), "challenge_comments", ["challenge_id"], unique=False)
    op.create_index(op.f("ix_challenge_comments_id"), "challenge_comments", ["id"], unique=False)
    op.create_index(op.f("ix_challenge_comments_user_id"), "challenge_comments", ["user_id"], unique=False)

    op.create_table(
        "submission_execution_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="local"),
        sa.Column("language", sa.String(length=32), nullable=False, server_default="python"),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column(
            "status",
            sa.Enum("queued", "running", "completed", "failed", "timed_out", name="executionjobstatus"),
            nullable=False,
            server_default="queued",
        ),
        sa.Column("runtime_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("memory_kb", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("diagnostics", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["submission_id"], ["submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_submission_execution_jobs_id"), "submission_execution_jobs", ["id"], unique=False)
    op.create_index(op.f("ix_submission_execution_jobs_idempotency_key"), "submission_execution_jobs", ["idempotency_key"], unique=True)
    op.create_index(op.f("ix_submission_execution_jobs_status"), "submission_execution_jobs", ["status"], unique=False)
    op.create_index(op.f("ix_submission_execution_jobs_submission_id"), "submission_execution_jobs", ["submission_id"], unique=False)


def downgrade() -> None:
    op.drop_table("submission_execution_jobs")
    op.drop_table("challenge_comments")
    op.drop_table("challenge_bookmarks")

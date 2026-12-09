"""daily checkins and referrals

Revision ID: 0021_rewards_referrals
Revises: 0020_snippets
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0021_rewards_referrals"
down_revision: Union[str, None] = "0020_snippets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "daily_checkins",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("checkin_date", sa.String(length=16), nullable=False),
        sa.Column("xp_awarded", sa.Integer(), nullable=False, server_default="25"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "checkin_date", name="uq_user_daily_checkin"),
    )
    op.create_index(op.f("ix_daily_checkins_checkin_date"), "daily_checkins", ["checkin_date"], unique=False)
    op.create_index(op.f("ix_daily_checkins_id"), "daily_checkins", ["id"], unique=False)
    op.create_index(op.f("ix_daily_checkins_user_id"), "daily_checkins", ["user_id"], unique=False)

    op.create_table(
        "referral_invites",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("referrer_id", sa.Integer(), nullable=False),
        sa.Column("referral_code", sa.String(length=32), nullable=False),
        sa.Column("redeemed_by_user_id", sa.Integer(), nullable=True),
        sa.Column("bonus_xp", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["redeemed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["referrer_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_referral_invites_id"), "referral_invites", ["id"], unique=False)
    op.create_index(op.f("ix_referral_invites_referral_code"), "referral_invites", ["referral_code"], unique=True)
    op.create_index(op.f("ix_referral_invites_referrer_id"), "referral_invites", ["referrer_id"], unique=False)


def downgrade() -> None:
    op.drop_table("referral_invites")
    op.drop_table("daily_checkins")

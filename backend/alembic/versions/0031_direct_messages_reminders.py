"""direct messages and scheduled reminders

Revision ID: 0031_direct_messages_reminders
Revises: 0030_paid_events
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0031_direct_messages_reminders"
down_revision = "0030_paid_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "direct_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sender_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipient_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_direct_messages_sender_id", "direct_messages", ["sender_id"])
    op.create_index("ix_direct_messages_recipient_id", "direct_messages", ["recipient_id"])

    op.create_table(
        "scheduled_reminders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reminder_type", sa.String(length=48), nullable=False),
        sa.Column("reference_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scheduled_reminders_user_id", "scheduled_reminders", ["user_id"])
    op.create_index("ix_scheduled_reminders_remind_at", "scheduled_reminders", ["remind_at"])
    op.create_index("ix_scheduled_reminders_sent", "scheduled_reminders", ["sent"])


def downgrade() -> None:
    op.drop_index("ix_scheduled_reminders_sent", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_remind_at", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_user_id", table_name="scheduled_reminders")
    op.drop_table("scheduled_reminders")
    op.drop_index("ix_direct_messages_recipient_id", table_name="direct_messages")
    op.drop_index("ix_direct_messages_sender_id", table_name="direct_messages")
    op.drop_table("direct_messages")

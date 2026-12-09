"""paid events and ticket records

Revision ID: 0030_paid_events
Revises: 0029_portfolio_settings
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0030_paid_events"
down_revision = "0029_portfolio_settings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "paid_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("host_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tournament_id", sa.Integer(), sa.ForeignKey("tournaments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("ticket_price_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="usd"),
        sa.Column("capacity", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("tickets_sold", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_paid_events_host_user_id", "paid_events", ["host_user_id"])

    op.create_table(
        "paid_event_tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.Integer(), sa.ForeignKey("paid_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount_paid_cents", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="confirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_paid_event_tickets_event_id", "paid_event_tickets", ["event_id"])
    op.create_index("ix_paid_event_tickets_user_id", "paid_event_tickets", ["user_id"])
    op.create_index("ix_paid_event_tickets_idempotency_key", "paid_event_tickets", ["idempotency_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_paid_event_tickets_idempotency_key", table_name="paid_event_tickets")
    op.drop_index("ix_paid_event_tickets_user_id", table_name="paid_event_tickets")
    op.drop_index("ix_paid_event_tickets_event_id", table_name="paid_event_tickets")
    op.drop_table("paid_event_tickets")
    op.drop_index("ix_paid_events_host_user_id", table_name="paid_events")
    op.drop_table("paid_events")

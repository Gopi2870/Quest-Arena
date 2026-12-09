"""reward catalog, redemptions, and configurable reward rules

Revision ID: 0026_gamification_rewards_v2
Revises: 0025_design_engine_v2
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0026_gamification_rewards_v2"
down_revision = "0025_design_engine_v2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reward_catalog_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("xp_cost", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="perk"),
        sa.Column("stock_remaining", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reward_catalog_items_code", "reward_catalog_items", ["code"], unique=True)

    op.create_table(
        "reward_redemptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "reward_item_id",
            sa.Integer(),
            sa.ForeignKey("reward_catalog_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("xp_spent", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="fulfilled"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reward_redemptions_user_id", "reward_redemptions", ["user_id"])
    op.create_index("ix_reward_redemptions_idempotency_key", "reward_redemptions", ["idempotency_key"], unique=True)

    op.create_table(
        "reward_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("rule_key", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("xp_amount", sa.Integer(), nullable=False),
        sa.Column("max_per_day", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_reward_rules_rule_key", "reward_rules", ["rule_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_reward_rules_rule_key", table_name="reward_rules")
    op.drop_table("reward_rules")
    op.drop_index("ix_reward_redemptions_idempotency_key", table_name="reward_redemptions")
    op.drop_index("ix_reward_redemptions_user_id", table_name="reward_redemptions")
    op.drop_table("reward_redemptions")
    op.drop_index("ix_reward_catalog_items_code", table_name="reward_catalog_items")
    op.drop_table("reward_catalog_items")

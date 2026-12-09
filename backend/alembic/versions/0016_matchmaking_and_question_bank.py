"""matchmaking, elo ratings, and question bank

Revision ID: 0016_match_qbank
Revises: 0015_cohorts_promos
Create Date: 2026-12-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0016_match_qbank"
down_revision: Union[str, None] = "0015_cohorts_promos"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "player_ratings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("elo", sa.Integer(), nullable=False, server_default="1200"),
        sa.Column("wins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("losses", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(op.f("ix_player_ratings_elo"), "player_ratings", ["elo"], unique=False)
    op.create_index(op.f("ix_player_ratings_id"), "player_ratings", ["id"], unique=False)
    op.create_index(op.f("ix_player_ratings_user_id"), "player_ratings", ["user_id"], unique=True)

    op.create_table(
        "matchmaking_tickets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="quiz"),
        sa.Column("elo_snapshot", sa.Integer(), nullable=False, server_default="1200"),
        sa.Column(
            "status",
            sa.Enum("queued", "matched", "canceled", name="matchmakingstatus"),
            nullable=False,
            server_default="queued",
        ),
        sa.Column("matched_room_code", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_matchmaking_tickets_id"), "matchmaking_tickets", ["id"], unique=False)
    op.create_index(op.f("ix_matchmaking_tickets_status"), "matchmaking_tickets", ["status"], unique=False)
    op.create_index(op.f("ix_matchmaking_tickets_user_id"), "matchmaking_tickets", ["user_id"], unique=False)

    op.create_table(
        "question_bank_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="quiz"),
        sa.Column("difficulty", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("topic", sa.String(length=100), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(length=32), nullable=False, server_default="single"),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_answer", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("usage_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_question_bank_items_author_id"), "question_bank_items", ["author_id"], unique=False)
    op.create_index(op.f("ix_question_bank_items_category"), "question_bank_items", ["category"], unique=False)
    op.create_index(op.f("ix_question_bank_items_difficulty"), "question_bank_items", ["difficulty"], unique=False)
    op.create_index(op.f("ix_question_bank_items_id"), "question_bank_items", ["id"], unique=False)
    op.create_index(op.f("ix_question_bank_items_topic"), "question_bank_items", ["topic"], unique=False)


def downgrade() -> None:
    op.drop_table("question_bank_items")
    op.drop_table("matchmaking_tickets")
    op.drop_table("player_ratings")

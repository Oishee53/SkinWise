"""Searches, recommendations, exclusions, reaction reports, check-ins and the AI call log."""

from typing import Any

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"


def _user() -> "sa.Column[Any]":
    return sa.Column(
        "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "search_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        _user(),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column(
            "replaces_item_id",
            sa.Uuid(),
            sa.ForeignKey("routine_items.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("assessment_id", sa.Uuid(), nullable=False),
        sa.Column("profile_version", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("ai_used", sa.Boolean(), nullable=False),
        sa.Column("banners", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("compose_reason", sa.Text(), nullable=True),
        sa.Column("empty_slots", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("mode IN ('REPLACE','SCRATCH')", name="search_runs_mode"),
        sa.CheckConstraint("status IN ('DONE','NO_MATCH','FAILED')", name="search_runs_status"),
    )
    op.create_index("search_runs_user_time_idx", "search_runs", ["user_id", "created_at"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        _user(),
        sa.Column(
            "search_run_id",
            sa.Uuid(),
            sa.ForeignKey("search_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            sa.Uuid(),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reason_is_ai", sa.Boolean(), nullable=False),
        sa.Column("ai_caution", sa.Text(), nullable=True),
        sa.Column("cautions", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("time_of_day", sa.Text(), nullable=True),
        sa.Column("in_plan", sa.Boolean(), nullable=False),
    )

    op.create_table(
        "product_exclusions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        _user(),
        sa.Column(
            "product_id", sa.Uuid(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=True
        ),
        sa.Column("normalised_name", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reason IN ('USER_CHOSE','STOPPED','RED_FLAG')", name="product_exclusions_reason"
        ),
        sa.CheckConstraint(
            "product_id IS NOT NULL OR normalised_name IS NOT NULL", name="product_exclusions_what"
        ),
    )
    op.create_index("product_exclusions_user_idx", "product_exclusions", ["user_id"])

    op.create_table(
        "reaction_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        _user(),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "routine_item_id",
            sa.Uuid(),
            sa.ForeignKey("routine_items.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "product_id",
            sa.Uuid(),
            sa.ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("normalised_name", sa.Text(), nullable=True),
        sa.Column("product_label", sa.Text(), nullable=True),
        sa.Column("earlier_status", sa.Text(), nullable=True),
        sa.Column("symptoms", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("onset", sa.Text(), nullable=True),
        sa.Column("strength", sa.Integer(), nullable=True),
        sa.Column("eased_after_washing", sa.Boolean(), nullable=True),
        sa.Column("red_flag", sa.Boolean(), nullable=False),
        sa.Column("red_flag_rule_id", sa.Text(), nullable=True),
        sa.Column("question_waiting", sa.Boolean(), nullable=False),
        sa.Column("waiting_signs", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("read_by", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "strength IS NULL OR strength BETWEEN 1 AND 5", name="reaction_strength"
        ),
    )
    op.create_index("reaction_reports_user_idx", "reaction_reports", ["user_id"])

    op.create_table(
        "checkins",
        sa.Column("id", sa.Uuid(), primary_key=True),
        _user(),
        sa.Column(
            "routine_item_id",
            sa.Uuid(),
            sa.ForeignKey("routine_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.UniqueConstraint("routine_item_id", "sequence", name="checkins_item_sequence"),
    )
    op.create_index("checkins_user_idx", "checkins", ["user_id"])

    # Counts calls for the AI limits. No prompt, answer or health data is stored.
    op.create_table(
        "ai_calls",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("job", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ai_calls_time_idx", "ai_calls", ["created_at"])


def downgrade() -> None:
    for table in (
        "ai_calls",
        "checkins",
        "reaction_reports",
        "product_exclusions",
        "recommendations",
        "search_runs",
    ):
        op.drop_table(table)

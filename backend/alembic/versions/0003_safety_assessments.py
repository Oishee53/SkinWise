"""Saved safety checks: outcome, fired rule ids, answers and the login session they were made in."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"


def upgrade() -> None:
    op.create_table(
        "safety_assessments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # Hash of the login session token. No foreign key: a stop must outlive the session.
        sa.Column("session_hash", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("rule_ids", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("rules_version", sa.Text(), nullable=False),
        sa.Column("answers", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('EMERGENCY', 'SEE_DERMATOLOGIST', 'PROCEED_WITH_CAUTION', 'PROCEED')",
            name="safety_assessments_outcome_known",
        ),
    )
    op.create_index(
        "safety_assessments_user_created_idx", "safety_assessments", ["user_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("safety_assessments")

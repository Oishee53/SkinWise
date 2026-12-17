"""Skin profiles: one row per user, with a version that rises on every real change."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"


def upgrade() -> None:
    op.create_table(
        "skin_profiles",
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("skin_type", sa.Text(), nullable=False),
        sa.Column("acne_prone", sa.Text(), nullable=False),
        sa.Column("dehydrated", sa.Text(), nullable=False),
        sa.Column("sensitive", sa.Text(), nullable=False),
        sa.Column("top_goal", sa.Text(), nullable=False),
        sa.Column("other_concerns", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("weather", sa.Text(), nullable=False),
        sa.Column("air_conditioning", sa.Boolean(), nullable=True),
        sa.Column("avoid_list", postgresql.JSONB(), nullable=False),
        sa.Column("budget_bdt", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("budget_bdt BETWEEN 1 AND 100000", name="skin_profiles_budget_range"),
        sa.CheckConstraint("version >= 1", name="skin_profiles_version_positive"),
    )


def downgrade() -> None:
    op.drop_table("skin_profiles")

"""Products (shared catalogue) and routine items (the user's own and chosen products)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | None = "0004"

CATEGORIES = "('CLEANSER','MOISTURISER','SUNSCREEN','TARGETED','OTHER')"


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("source_url", sa.Text(), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("brand", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("price_bdt", sa.Integer(), nullable=True),
        sa.Column("in_stock", sa.Boolean(), nullable=True),
        sa.Column("ingredient_text", sa.Text(), nullable=True),
        sa.Column("ingredients", postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column("price_fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingredients_fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"category IN {CATEGORIES}", name="products_category"),
        sa.CheckConstraint("price_bdt IS NULL OR price_bdt > 0", name="products_price"),
    )
    op.create_index("products_category_idx", "products", ["category"])

    op.create_table(
        "routine_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("time_of_day", sa.Text(), nullable=False),
        sa.Column(
            "product_id",
            sa.Uuid(),
            sa.ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("typed_name", sa.Text(), nullable=True),
        sa.Column("ingredient_names", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("ingredients_readable", sa.Boolean(), nullable=False),
        sa.Column(
            "replaces_item_id",
            sa.Uuid(),
            sa.ForeignKey("routine_items.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=True),
        sa.Column("plan_order", sa.Integer(), nullable=True),
        sa.Column("patch_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("in_use_since", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"category IN {CATEGORIES}", name="routine_items_category"),
        sa.CheckConstraint(
            "time_of_day IN ('MORNING','EVENING','BOTH')", name="routine_items_time"
        ),
        sa.CheckConstraint(
            "status IN ('PLANNED','PATCH_TESTING','IN_USE','STOPPED')", name="routine_items_status"
        ),
        sa.CheckConstraint("source IN ('OWN','APP')", name="routine_items_source"),
    )
    op.create_index("routine_items_user_idx", "routine_items", ["user_id"])
    # R-ONE-01: at most one patch test per user, enforced by the database (slice 4c).
    op.create_index(
        "routine_items_one_patch_test",
        "routine_items",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PATCH_TESTING'"),
    )


def downgrade() -> None:
    op.drop_table("routine_items")
    op.drop_table("products")

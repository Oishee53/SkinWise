"""Table definitions. The migrations in alembic/versions are the source of truth."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

metadata = MetaData()

users = Table(
    "users",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("email", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("age_band", Text, nullable=False),
    Column("failed_login_count", Integer, nullable=False),
    Column("locked_until", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

safety_assessments = Table(
    "safety_assessments",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("session_hash", Text, nullable=False),
    Column("outcome", Text, nullable=False),
    Column("rule_ids", ARRAY(Text), nullable=False),
    Column("rules_version", Text, nullable=False),
    Column("answers", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

skin_profiles = Table(
    "skin_profiles",
    metadata,
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("skin_type", Text, nullable=False),
    Column("acne_prone", Text, nullable=False),
    Column("dehydrated", Text, nullable=False),
    Column("sensitive", Text, nullable=False),
    Column("top_goal", Text, nullable=False),
    Column("other_concerns", ARRAY(Text), nullable=False),
    Column("weather", Text, nullable=False),
    Column("air_conditioning", Boolean),
    Column("avoid_list", JSONB, nullable=False),
    Column("budget_bdt", Integer, nullable=False),
    Column("version", Integer, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", Text, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

products = Table(
    "products",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("source_url", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("brand", Text, nullable=False),
    Column("category", Text, nullable=False),
    Column("price_bdt", Integer),
    Column("in_stock", Boolean),
    Column("ingredient_text", Text),
    Column("ingredients", ARRAY(Text)),
    Column("price_fetched_at", DateTime(timezone=True)),
    Column("ingredients_fetched_at", DateTime(timezone=True)),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

routine_items = Table(
    "routine_items",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("source", Text, nullable=False),
    Column("category", Text, nullable=False),
    Column("time_of_day", Text, nullable=False),
    Column("product_id", Uuid, ForeignKey("products.id", ondelete="SET NULL")),
    Column("typed_name", Text),
    Column("ingredient_names", ARRAY(Text), nullable=False),
    Column("ingredients_readable", Boolean, nullable=False),
    Column("replaces_item_id", Uuid, ForeignKey("routine_items.id", ondelete="SET NULL")),
    Column("status", Text, nullable=False),
    Column("plan_id", Uuid),
    Column("plan_order", Integer),
    Column("patch_started_at", DateTime(timezone=True)),
    Column("in_use_since", DateTime(timezone=True)),
    Column("stopped_at", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

search_runs = Table(
    "search_runs",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("mode", Text, nullable=False),
    Column("category", Text),
    Column("replaces_item_id", Uuid, ForeignKey("routine_items.id", ondelete="SET NULL")),
    Column("assessment_id", Uuid, nullable=False),
    Column("profile_version", Integer, nullable=False),
    Column("status", Text, nullable=False),
    Column("failure_reason", Text),
    Column("ai_used", Boolean, nullable=False),
    Column("banners", ARRAY(Text), nullable=False),
    Column("compose_reason", Text),
    Column("empty_slots", JSONB, nullable=False),
    Column("agent_steps", ARRAY(Text), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

recommendations = Table(
    "recommendations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("search_run_id", Uuid, ForeignKey("search_runs.id", ondelete="CASCADE"), nullable=False),
    Column("product_id", Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
    Column("category", Text, nullable=False),
    Column("rank", Integer, nullable=False),
    Column("reason", Text, nullable=False),
    Column("reason_is_ai", Boolean, nullable=False),
    Column("ai_caution", Text),
    Column("cautions", ARRAY(Text), nullable=False),
    Column("time_of_day", Text),
    Column("in_plan", Boolean, nullable=False),
    Column("matches", JSONB, nullable=False),
    Column("compatibility", Text),
)

product_exclusions = Table(
    "product_exclusions",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("product_id", Uuid, ForeignKey("products.id", ondelete="CASCADE")),
    Column("normalised_name", Text),
    Column("reason", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

reaction_reports = Table(
    "reaction_reports",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("message", Text),
    Column("routine_item_id", Uuid, ForeignKey("routine_items.id", ondelete="SET NULL")),
    Column("product_id", Uuid, ForeignKey("products.id", ondelete="SET NULL")),
    Column("normalised_name", Text),
    Column("product_label", Text),
    Column("earlier_status", Text),
    Column("symptoms", ARRAY(Text), nullable=False),
    Column("onset", Text),
    Column("strength", Integer),
    Column("eased_after_washing", Boolean),
    Column("red_flag", Boolean, nullable=False),
    Column("red_flag_rule_id", Text),
    Column("question_waiting", Boolean, nullable=False),
    Column("waiting_signs", ARRAY(Text), nullable=False),
    Column("read_by", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

checkins = Table(
    "checkins",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column(
        "routine_item_id", Uuid, ForeignKey("routine_items.id", ondelete="CASCADE"), nullable=False
    ),
    Column("sequence", Integer, nullable=False),
    Column("due_at", DateTime(timezone=True), nullable=False),
    Column("answered_at", DateTime(timezone=True)),
    Column("answer", Text),
    Column("details", JSONB),
)

ai_calls = Table(
    "ai_calls",
    metadata,
    Column("id", Uuid, primary_key=True),
    # SET NULL: a deleted account's calls still count for the daily limit, without an owner.
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="SET NULL")),
    Column("job", Text, nullable=False),
    Column("outcome", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

chats = Table(
    "chats",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("user_id", Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("title", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("used_at", DateTime(timezone=True), nullable=False),
)

chat_turns = Table(
    "chat_turns",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("chat_id", Uuid, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False),
    Column("number", Integer, nullable=False),
    Column("question", Text, nullable=False),
    Column("kind", Text, nullable=False),
    Column("answer", Text, nullable=False),
    Column("steps", ARRAY(Text), nullable=False),
    Column("search_ids", ARRAY(Uuid), nullable=False),
    Column("more", Integer, nullable=False),
    Column("report_id", Uuid, ForeignKey("reaction_reports.id", ondelete="SET NULL")),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

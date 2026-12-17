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

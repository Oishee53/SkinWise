"""Deleting an account keeps the count of its AI calls, without saying whose they were.

The daily limit counts every call. Before this, deleting an account gave its calls back."""

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"


def _user_key(when_deleted: str) -> None:
    op.drop_constraint("ai_calls_user_id_fkey", "ai_calls", type_="foreignkey")
    op.create_foreign_key(
        "ai_calls_user_id_fkey", "ai_calls", "users", ["user_id"], ["id"], ondelete=when_deleted
    )


def upgrade() -> None:
    _user_key("SET NULL")


def downgrade() -> None:
    _user_key("CASCADE")

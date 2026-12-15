"""Empty first migration, so the schema has a version."""

revision: str = "0001"
down_revision: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

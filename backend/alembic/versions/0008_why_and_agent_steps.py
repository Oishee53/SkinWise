"""Why a product was suggested (ingredient and concern), how it fits next to the others, and what
each agent did (feature 28). Older rows get empty values."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: str | None = "0007"


def upgrade() -> None:
    op.add_column(
        "recommendations",
        sa.Column("matches", postgresql.JSONB(), nullable=False, server_default="[]"),
    )
    op.add_column("recommendations", sa.Column("compatibility", sa.Text(), nullable=True))
    op.add_column(
        "search_runs",
        sa.Column("agent_steps", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("search_runs", "agent_steps")
    op.drop_column("recommendations", "compatibility")
    op.drop_column("recommendations", "matches")

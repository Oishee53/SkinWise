"""Run migrations against the database named in the settings."""

from alembic import context

from app.config import load_settings
from app.db import create_db_engine


def run() -> None:
    engine = create_db_engine(load_settings().database_url)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


run()

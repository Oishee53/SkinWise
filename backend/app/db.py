"""Database connection."""

from sqlalchemy import Engine, create_engine, text


def create_db_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,
        # Query values can hold health data, so they never go into error messages.
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )


def read_schema_version(engine: Engine) -> str:
    with engine.connect() as connection:
        query = text("SELECT version_num FROM alembic_version")
        return str(connection.execute(query).scalar_one())

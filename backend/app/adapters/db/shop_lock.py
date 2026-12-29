"""One reader of the shop at a time, over all containers. The reload and the live check each keep
one request a second, so together they would make two."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Connection, Engine, func, select

_SHOP = 3107  # any number, the same everywhere


@contextmanager
def whole_shop(engine: Engine) -> Iterator[None]:
    """For the reload. Waits until the questions that read the shop are done."""
    with engine.connect() as connection:
        connection.execute(select(func.pg_advisory_xact_lock(_SHOP)))
        yield


def shop_is_free(connection: Connection) -> bool:
    """For one question. True keeps a reload waiting until this transaction ends."""
    query = select(func.pg_try_advisory_xact_lock_shared(_SHOP))
    return bool(connection.execute(query).scalar_one())

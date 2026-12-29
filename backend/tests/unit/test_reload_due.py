"""When the saved shop products are read again (feature 31, slice 1)."""

from datetime import UTC, datetime, timedelta

from app.reload import is_due

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
FRESH = NOW - timedelta(hours=23)
OLD = NOW - timedelta(hours=24)


def test_an_empty_catalogue_is_due() -> None:
    assert is_due([], NOW)


def test_a_day_old_catalogue_is_due_and_a_younger_one_is_not() -> None:
    assert is_due([OLD, OLD], NOW)
    assert not is_due([FRESH, FRESH], NOW)


def test_a_reload_that_stopped_halfway_is_due_again() -> None:
    assert is_due([FRESH, OLD, OLD], NOW)


def test_products_the_shop_no_longer_has_do_not_cause_a_reload_every_hour() -> None:
    assert not is_due([FRESH, FRESH, OLD, None], NOW)


def test_products_without_a_date_count_as_old() -> None:
    assert is_due([None], NOW)

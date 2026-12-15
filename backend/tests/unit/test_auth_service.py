from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

import pytest
from argon2 import PasswordHasher

from app.domain.age_rule import AgeBand
from app.services.auth_service import (
    AccountLocked,
    AuthService,
    EmailInvalid,
    EmailTaken,
    InvalidCredentials,
    SessionRecord,
    UnderAge,
    User,
    WeakPassword,
    hash_token,
)

NOW = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
EMAIL = "ana@example.com"
PASSWORD = "a-long-test-password"  # a test value, not a real password
BAND = AgeBand.FROM_18_TO_49


class FakeUsers:
    def __init__(self) -> None:
        self.rows: dict[UUID, User] = {}

    def add(self, user: User) -> None:
        if any(row.email == user.email for row in self.rows.values()):
            raise EmailTaken
        self.rows[user.id] = replace(user)

    def get_by_email_for_update(self, email: str) -> User | None:
        return next((replace(row) for row in self.rows.values() if row.email == email), None)

    def get_by_id(self, user_id: UUID) -> User | None:
        row = self.rows.get(user_id)
        return replace(row) if row else None

    def save(self, user: User) -> None:
        self.rows[user.id] = replace(user)

    def delete(self, user_id: UUID) -> None:
        self.rows.pop(user_id, None)


class FakeSessions:
    def __init__(self) -> None:
        self.rows: dict[str, SessionRecord] = {}

    def add(self, token_hash: str, user_id: UUID, expires_at: datetime) -> None:
        self.rows[token_hash] = SessionRecord(user_id, expires_at)

    def get(self, token_hash: str) -> SessionRecord | None:
        return self.rows.get(token_hash)

    def delete(self, token_hash: str) -> None:
        self.rows.pop(token_hash, None)

    def delete_for_user(self, user_id: UUID) -> None:
        self.rows = {key: row for key, row in self.rows.items() if row.user_id != user_id}


@pytest.fixture
def users() -> FakeUsers:
    return FakeUsers()


@pytest.fixture
def sessions() -> FakeSessions:
    return FakeSessions()


@pytest.fixture
def service(users: FakeUsers, sessions: FakeSessions) -> AuthService:
    return AuthService(users, sessions)


def test_under_18_is_refused_and_nothing_is_stored(
    service: AuthService, users: FakeUsers, sessions: FakeSessions
) -> None:
    with pytest.raises(UnderAge):
        service.register(EMAIL, PASSWORD, AgeBand.UNDER_18, NOW)

    assert users.rows == {}
    assert sessions.rows == {}


@pytest.mark.parametrize("password", ["", "short", "123456789", "x" * 201])
def test_a_password_outside_10_to_200_characters_is_refused(
    service: AuthService, users: FakeUsers, password: str
) -> None:
    with pytest.raises(WeakPassword):
        service.register(EMAIL, password, BAND, NOW)

    assert users.rows == {}


@pytest.mark.parametrize("password", ["1234567890", "x" * 200])
def test_a_password_of_10_or_200_characters_is_accepted(
    service: AuthService, password: str
) -> None:
    user, _ = service.register(EMAIL, password, BAND, NOW)

    assert user.email == EMAIL


@pytest.mark.parametrize(
    "email",
    [
        "",
        "no-at-sign",
        "a@b",
        "a b@example.com",
        "@example.com",
        "a\x00b@example.com",  # NUL: the database refuses it
        "ana@example.com​",  # zero-width space
        "a‍b@example.com",  # zero-width joiner
        "a­b@example.com",  # soft hyphen
        "a\x1fb@example.com",  # control character
        "x" * 243 + "@example.com",  # 255 characters
    ],
)
def test_an_email_that_is_not_an_address_is_refused(
    service: AuthService, users: FakeUsers, email: str
) -> None:
    with pytest.raises(EmailInvalid):
        service.register(email, PASSWORD, BAND, NOW)

    assert users.rows == {}


def test_an_email_of_254_characters_is_accepted(service: AuthService) -> None:
    service.register("x" * 242 + "@example.com", PASSWORD, BAND, NOW)


def test_an_email_already_used_is_refused_whatever_its_case(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)

    with pytest.raises(EmailTaken):
        service.register("  ANA@Example.com ", PASSWORD, BAND, NOW)


def test_a_look_alike_of_a_used_email_is_the_same_email(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)

    with pytest.raises(EmailTaken):
        service.register("ａna@example.com", PASSWORD, BAND, NOW)  # fullwidth "a"


def test_login_accepts_the_email_in_any_case_with_spaces(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)

    user, _ = service.login("  ANA@Example.com ", PASSWORD, NOW)

    assert user.email == EMAIL


def test_wrong_passwords_typed_with_a_different_case_of_the_email_count_towards_the_lock(
    service: AuthService,
) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)
    for variant in [
        "ANA@example.com",
        " ana@example.com",
        "Ana@Example.com",
        "ana@EXAMPLE.com",
        "ana@example.com",
    ]:
        with pytest.raises(InvalidCredentials):
            service.login(variant, "not-the-password", NOW)

    with pytest.raises(AccountLocked):
        service.login(EMAIL, PASSWORD, NOW)


class CountingHasher(PasswordHasher):
    def __init__(self) -> None:
        super().__init__()
        self.verified = 0

    def verify(self, hash: str | bytes, password: str | bytes) -> Literal[True]:
        self.verified += 1
        return super().verify(hash, password)


@pytest.mark.parametrize("email", ["nobody@example.com", "a\x00b@example.com"])
def test_an_unknown_or_unusable_email_still_costs_one_password_check(email: str) -> None:
    hasher = CountingHasher()
    service = AuthService(FakeUsers(), FakeSessions(), hasher)

    with pytest.raises(InvalidCredentials):
        service.login(email, PASSWORD, NOW)

    assert hasher.verified == 1


def test_the_password_is_stored_as_an_argon2_hash(service: AuthService, users: FakeUsers) -> None:
    user, _ = service.register(EMAIL, PASSWORD, BAND, NOW)

    stored = users.rows[user.id].password_hash
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored


def test_the_email_is_stored_trimmed_and_in_lower_case(
    service: AuthService, users: FakeUsers
) -> None:
    user, _ = service.register("  Ana@Example.COM ", PASSWORD, BAND, NOW)

    assert users.rows[user.id].email == EMAIL


def test_unknown_email_and_wrong_password_fail_the_same_way(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)

    with pytest.raises(InvalidCredentials) as unknown:
        service.login("nobody@example.com", PASSWORD, NOW)
    with pytest.raises(InvalidCredentials) as wrong:
        service.login(EMAIL, "not-the-password", NOW)

    assert type(unknown.value) is type(wrong.value)
    assert str(unknown.value) == str(wrong.value)


def test_five_wrong_passwords_lock_the_account_for_15_minutes(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)
    for _ in range(5):
        with pytest.raises(InvalidCredentials):
            service.login(EMAIL, "not-the-password", NOW)

    with pytest.raises(AccountLocked):
        service.login(EMAIL, PASSWORD, NOW + timedelta(minutes=14, seconds=59))

    user, _ = service.login(EMAIL, PASSWORD, NOW + timedelta(minutes=15))
    assert user.email == EMAIL


def test_four_wrong_passwords_do_not_lock_and_a_good_login_resets_the_count(
    service: AuthService,
) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)
    for _ in range(2):
        for _ in range(4):
            with pytest.raises(InvalidCredentials):
                service.login(EMAIL, "not-the-password", NOW)
        service.login(EMAIL, PASSWORD, NOW)


def test_the_count_starts_again_after_a_lock_has_ended(service: AuthService) -> None:
    service.register(EMAIL, PASSWORD, BAND, NOW)
    for _ in range(5):
        with pytest.raises(InvalidCredentials):
            service.login(EMAIL, "not-the-password", NOW)
    later = NOW + timedelta(minutes=16)

    with pytest.raises(InvalidCredentials):
        service.login(EMAIL, "not-the-password", later)
    service.login(EMAIL, PASSWORD, later)


def test_only_a_hash_of_the_session_token_is_stored(
    service: AuthService, sessions: FakeSessions
) -> None:
    _, token = service.register(EMAIL, PASSWORD, BAND, NOW)

    assert list(sessions.rows) == [hash_token(token)]
    assert token not in sessions.rows


def test_a_session_works_for_7_days_and_not_after(service: AuthService) -> None:
    user, token = service.register(EMAIL, PASSWORD, BAND, NOW)

    found = service.user_for_token(token, NOW + timedelta(days=7) - timedelta(seconds=1))
    assert found is not None and found.id == user.id
    assert service.user_for_token(token, NOW + timedelta(days=7)) is None


def test_a_wrong_or_empty_token_finds_nobody(service: AuthService) -> None:
    _, token = service.register(EMAIL, PASSWORD, BAND, NOW)

    assert service.user_for_token(token + "x", NOW) is None
    assert service.user_for_token("", NOW) is None


def test_logout_makes_the_token_useless(service: AuthService) -> None:
    _, token = service.register(EMAIL, PASSWORD, BAND, NOW)

    service.logout(token)

    assert service.user_for_token(token, NOW) is None


def test_deleting_an_account_removes_the_user_and_the_sessions_only_for_that_user(
    service: AuthService, users: FakeUsers, sessions: FakeSessions
) -> None:
    first, _ = service.register(EMAIL, PASSWORD, BAND, NOW)
    second, second_token = service.register("bo@example.com", PASSWORD, BAND, NOW)

    service.delete_account(first.id)

    assert list(users.rows) == [second.id]
    assert list(sessions.rows) == [hash_token(second_token)]

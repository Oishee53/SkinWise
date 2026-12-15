"""Register, log in, log out and delete an account. The clock is always an input."""

import hashlib
import re
import secrets
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cache
from typing import Protocol
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.domain.age_rule import AgeBand, is_allowed

MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 200
MAX_EMAIL_LENGTH = 254
MAX_FAILED_LOGINS = 5
LOCK_DURATION = timedelta(minutes=15)
SESSION_LIFETIME = timedelta(days=7)
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class AuthError(Exception):
    pass


class UnderAge(AuthError):
    pass


class EmailInvalid(AuthError):
    pass


class WeakPassword(AuthError):
    pass


class EmailTaken(AuthError):
    pass


class InvalidCredentials(AuthError):
    """Wrong password and unknown email are the same error on purpose."""


class AccountLocked(AuthError):
    pass


@dataclass
class User:
    id: UUID
    email: str
    password_hash: str
    age_band: AgeBand
    created_at: datetime
    failed_login_count: int = 0
    locked_until: datetime | None = None


@dataclass(frozen=True)
class SessionRecord:
    user_id: UUID
    expires_at: datetime


class UserRepository(Protocol):
    def add(self, user: User) -> None: ...
    def get_by_email_for_update(self, email: str) -> User | None:
        """Finds the user and keeps the row locked until the transaction ends."""
        ...

    def get_by_id(self, user_id: UUID) -> User | None: ...
    def save(self, user: User) -> None: ...
    def delete(self, user_id: UUID) -> None: ...


class SessionRepository(Protocol):
    def add(self, token_hash: str, user_id: UUID, expires_at: datetime) -> None: ...
    def get(self, token_hash: str) -> SessionRecord | None: ...
    def delete(self, token_hash: str) -> None: ...
    def delete_for_user(self, user_id: UUID) -> None: ...


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalise_email(email: str) -> str:
    # NFKC makes look-alikes (a fullwidth "a", for example) the same email as the plain one.
    return unicodedata.normalize("NFKC", email).strip().lower()


def is_usable_email(address: str) -> bool:
    """A normal address with no hidden characters (NUL, zero-width space, control codes)."""
    return (
        len(address) <= MAX_EMAIL_LENGTH
        and EMAIL_PATTERN.fullmatch(address) is not None
        and not any(unicodedata.category(char).startswith("C") for char in address)
    )


@cache
def _unused_hash() -> str:
    # Checked when the email is unknown, so both failures take about the same time.
    return PasswordHasher().hash("not a real password")


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        hasher: PasswordHasher | None = None,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._hasher = hasher or PasswordHasher()

    def register(
        self, email: str, password: str, age_band: AgeBand, now: datetime
    ) -> tuple[User, str]:
        if not is_allowed(age_band):
            raise UnderAge
        address = normalise_email(email)
        if not is_usable_email(address):
            raise EmailInvalid
        if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
            raise WeakPassword
        user = User(
            id=uuid4(),
            email=address,
            password_hash=self._hasher.hash(password),
            age_band=age_band,
            created_at=now,
        )
        self._users.add(user)
        return user, self._start_session(user.id, now)

    def login(self, email: str, password: str, now: datetime) -> tuple[User, str]:
        address = normalise_email(email)
        # The row stays locked until the route commits, so parallel guesses are counted one by
        # one. An address with hidden characters is treated as unknown (the database refuses NUL).
        user = self._users.get_by_email_for_update(address) if is_usable_email(address) else None
        if user is None:
            self._matches(_unused_hash(), password)
            raise InvalidCredentials
        if user.locked_until is not None:
            if user.locked_until > now:
                raise AccountLocked
            user.locked_until = None
            user.failed_login_count = 0
        if not self._matches(user.password_hash, password):
            user.failed_login_count += 1
            if user.failed_login_count >= MAX_FAILED_LOGINS:
                user.locked_until = now + LOCK_DURATION
            self._users.save(user)
            raise InvalidCredentials
        user.failed_login_count = 0
        user.locked_until = None
        self._users.save(user)
        return user, self._start_session(user.id, now)

    def user_for_token(self, token: str, now: datetime) -> User | None:
        record = self._sessions.get(hash_token(token))
        if record is None or record.expires_at <= now:
            return None
        return self._users.get_by_id(record.user_id)

    def logout(self, token: str) -> None:
        self._sessions.delete(hash_token(token))

    def delete_account(self, user_id: UUID) -> None:
        self._sessions.delete_for_user(user_id)
        self._users.delete(user_id)

    def _start_session(self, user_id: UUID, now: datetime) -> str:
        token = secrets.token_urlsafe(32)
        self._sessions.add(hash_token(token), user_id, now + SESSION_LIFETIME)
        return token

    def _matches(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False

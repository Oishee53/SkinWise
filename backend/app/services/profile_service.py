"""Keeps the skin profile and its version. A version rises only on a real change."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.domain.skin_profile import Profile, same_profile


@dataclass(frozen=True)
class StoredProfile:
    profile: Profile
    version: int


class ProfileRepository(Protocol):
    def get(self, user_id: UUID) -> StoredProfile | None: ...
    def get_for_update(self, user_id: UUID) -> StoredProfile | None: ...
    def add(self, user_id: UUID, profile: Profile, now: datetime) -> bool: ...
    def update(self, user_id: UUID, profile: Profile, version: int, now: datetime) -> None: ...


class ProfileService:
    def __init__(self, repository: ProfileRepository) -> None:
        self._repository = repository

    def get(self, user_id: UUID) -> StoredProfile | None:
        return self._repository.get(user_id)

    def save(self, user_id: UUID, profile: Profile, now: datetime) -> StoredProfile:
        """Saves the profile. The row is locked first, so parallel saves count one by one."""
        existing = self._repository.get_for_update(user_id)
        if existing is None:
            if self._repository.add(user_id, profile, now):
                return StoredProfile(profile, 1)
            # Another request created it between our read and our insert.
            existing = self._repository.get_for_update(user_id)
            if existing is None:  # pragma: no cover - the row cannot vanish while we wait
                raise RuntimeError("profile row missing after a conflict")
        if same_profile(existing.profile, profile):
            return existing
        version = existing.version + 1
        self._repository.update(user_id, profile, version, now)
        return StoredProfile(profile, version)

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Row, select, update
from sqlalchemy.dialects.postgresql import insert

from app.adapters.db.tables import skin_profiles as table
from app.domain.skin_profile import (
    Concern,
    Profile,
    SkinType,
    Tri,
    Weather,
    avoid_entries,
)
from app.services.profile_service import StoredProfile


def _values(profile: Profile) -> dict[str, Any]:
    return {
        "skin_type": profile.skin_type.value,
        "acne_prone": profile.acne_prone.value,
        "dehydrated": profile.dehydrated.value,
        "sensitive": profile.sensitive.value,
        "top_goal": profile.top_goal.value,
        "other_concerns": [concern.value for concern in profile.other_concerns],
        "weather": profile.weather.value,
        "air_conditioning": profile.air_conditioning,
        "avoid_list": [entry.text for entry in profile.avoid_list],
        "budget_bdt": profile.budget_bdt,
    }


def _to_stored(row: Row[Any]) -> StoredProfile:
    profile = Profile(
        skin_type=SkinType(row.skin_type),
        acne_prone=Tri(row.acne_prone),
        dehydrated=Tri(row.dehydrated),
        sensitive=Tri(row.sensitive),
        top_goal=Concern(row.top_goal),
        other_concerns=tuple(Concern(item) for item in row.other_concerns),
        weather=Weather(row.weather),
        air_conditioning=row.air_conditioning,
        # "Recognised" is worked out again on every read, so a wider pick-list applies at once.
        avoid_list=avoid_entries(row.avoid_list),
        budget_bdt=row.budget_bdt,
    )
    return StoredProfile(profile, row.version)


class SqlProfileRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self, user_id: UUID) -> StoredProfile | None:
        row = self._connection.execute(select(table).where(table.c.user_id == user_id)).first()
        return _to_stored(row) if row else None

    def get_for_update(self, user_id: UUID) -> StoredProfile | None:
        """Reads the row and keeps it locked until the route commits."""
        query = select(table).where(table.c.user_id == user_id).with_for_update()
        row = self._connection.execute(query).first()
        return _to_stored(row) if row else None

    def add(self, user_id: UUID, profile: Profile, now: datetime) -> bool:
        """Version 1. False if another request created the row first."""
        statement = (
            insert(table)
            .values(user_id=user_id, version=1, updated_at=now, **_values(profile))
            .on_conflict_do_nothing(index_elements=["user_id"])
        )
        return self._connection.execute(statement).rowcount == 1

    def update(self, user_id: UUID, profile: Profile, version: int, now: datetime) -> None:
        self._connection.execute(
            update(table)
            .where(table.c.user_id == user_id)
            .values(version=version, updated_at=now, **_values(profile))
        )

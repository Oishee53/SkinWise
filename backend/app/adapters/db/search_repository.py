from dataclasses import asdict
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Row, func, insert, select

from app.adapters.db.tables import recommendations as rec_table
from app.adapters.db.tables import search_runs as table
from app.domain.concern_fit import Match
from app.domain.records import Recommendation, SearchMode, SearchRun, SearchStatus
from app.domain.routine_rules import Category, TimeOfDay


def _to_run(row: Row[Any]) -> SearchRun:
    return SearchRun(
        id=row.id,
        user_id=row.user_id,
        mode=SearchMode(row.mode),
        category=Category(row.category) if row.category else None,
        replaces_item_id=row.replaces_item_id,
        assessment_id=row.assessment_id,
        profile_version=row.profile_version,
        status=SearchStatus(row.status),
        failure_reason=row.failure_reason,
        ai_used=row.ai_used,
        banners=tuple(row.banners),
        created_at=row.created_at,
        compose_reason=row.compose_reason,
        empty_slots=dict(row.empty_slots),
        agent_steps=tuple(row.agent_steps),
    )


def _to_rec(row: Row[Any]) -> Recommendation:
    return Recommendation(
        id=row.id,
        search_run_id=row.search_run_id,
        product_id=row.product_id,
        category=Category(row.category),
        rank=row.rank,
        reason=row.reason,
        reason_is_ai=row.reason_is_ai,
        cautions=tuple(row.cautions),
        ai_caution=row.ai_caution,
        time_of_day=TimeOfDay(row.time_of_day) if row.time_of_day else None,
        in_plan=row.in_plan,
        matches=tuple(Match(**match) for match in row.matches),
        compatibility=row.compatibility,
    )


class SqlSearchRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, run: SearchRun, recommendations: list[Recommendation]) -> None:
        self._connection.execute(
            insert(table).values(
                id=run.id,
                user_id=run.user_id,
                mode=run.mode.value,
                category=run.category.value if run.category else None,
                replaces_item_id=run.replaces_item_id,
                assessment_id=run.assessment_id,
                profile_version=run.profile_version,
                status=run.status.value,
                failure_reason=run.failure_reason,
                ai_used=run.ai_used,
                banners=list(run.banners),
                compose_reason=run.compose_reason,
                empty_slots=run.empty_slots,
                agent_steps=list(run.agent_steps),
                created_at=run.created_at,
            )
        )
        for rec in recommendations:
            self._connection.execute(
                insert(rec_table).values(
                    id=rec.id,
                    user_id=run.user_id,
                    search_run_id=run.id,
                    product_id=rec.product_id,
                    category=rec.category.value,
                    rank=rec.rank,
                    reason=rec.reason,
                    reason_is_ai=rec.reason_is_ai,
                    ai_caution=rec.ai_caution,
                    cautions=list(rec.cautions),
                    time_of_day=rec.time_of_day.value if rec.time_of_day else None,
                    in_plan=rec.in_plan,
                    matches=[asdict(match) for match in rec.matches],
                    compatibility=rec.compatibility,
                )
            )

    def get(self, user_id: UUID, run_id: UUID) -> SearchRun | None:
        query = select(table).where(table.c.id == run_id, table.c.user_id == user_id)
        row = self._connection.execute(query).first()
        return _to_run(row) if row else None

    def newest(self, user_id: UUID) -> SearchRun | None:
        query = select(table).where(table.c.user_id == user_id)
        row = self._connection.execute(query.order_by(table.c.created_at.desc()).limit(1)).first()
        return _to_run(row) if row else None

    def recommendations(self, run_id: UUID) -> list[Recommendation]:
        query = (
            select(rec_table)
            .where(rec_table.c.search_run_id == run_id)
            .order_by(rec_table.c.category, rec_table.c.rank)
        )
        return [_to_rec(row) for row in self._connection.execute(query)]

    def recommendation(self, user_id: UUID, rec_id: UUID) -> Recommendation | None:
        query = select(rec_table).where(rec_table.c.id == rec_id, rec_table.c.user_id == user_id)
        row = self._connection.execute(query).first()
        return _to_rec(row) if row else None

    def count_since(self, user_id: UUID, since: datetime) -> int:
        query = select(func.count()).where(table.c.user_id == user_id, table.c.created_at >= since)
        return int(self._connection.execute(query).scalar_one())

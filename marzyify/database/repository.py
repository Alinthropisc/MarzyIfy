"""Generic async repository — the data-access layer over an AsyncSession.

Subclass and set `model`; inject a session (usually the request-scoped one)::

    class PostRepository(Repository[Post]):
        model = Post

        async def published(self) -> Sequence[Post]:
            return await self.find_by(published=True)

Repositories keep SQLAlchemy query details out of handlers/services and are
trivially provided through Dishka (one per request, sharing the request
session, so no extra connections are opened).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from sqlalchemy import Select, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession


class RecordNotFound(Exception):
    """Raised by `get_or_fail` when no row matches."""


class Repository[ModelT]:
    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # --- reads ------------------------------------------------------------
    def query(self) -> Select:
        """Base SELECT for the model; override to add default scoping."""
        return select(self.model)

    async def get(self, pk: Any) -> ModelT | None:
        return await self.session.get(self.model, pk)

    async def get_or_fail(self, pk: Any) -> ModelT:
        instance = await self.get(pk)
        if instance is None:
            raise RecordNotFound(f"{self.model.__name__} {pk!r} not found")
        return instance

    async def all(self) -> Sequence[ModelT]:
        return (await self.session.execute(self.query())).scalars().all()

    async def find_by(self, **filters: Any) -> Sequence[ModelT]:
        stmt = self.query().filter_by(**filters)
        return (await self.session.execute(stmt)).scalars().all()

    async def first_by(self, **filters: Any) -> ModelT | None:
        stmt = self.query().filter_by(**filters).limit(1)
        return (await self.session.execute(stmt)).scalars().first()

    async def count(self, **filters: Any) -> int:
        stmt = select(func.count()).select_from(self.model)
        if filters:
            stmt = stmt.filter_by(**filters)
        return int(await self.session.scalar(stmt) or 0)

    async def exists(self, **filters: Any) -> bool:
        return await self.first_by(**filters) is not None

    # --- writes (flush, not commit — the session CM owns the transaction) -
    async def add(self, instance: ModelT) -> ModelT:
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def add_all(self, instances: Sequence[ModelT]) -> Sequence[ModelT]:
        self.session.add_all(list(instances))
        await self.session.flush()
        return instances

    async def create(self, **values: Any) -> ModelT:
        return await self.add(self.model(**values))

    async def delete(self, instance: ModelT) -> None:
        await self.session.delete(instance)
        await self.session.flush()

    async def delete_by(self, **filters: Any) -> int:
        stmt = delete(self.model).filter_by(**filters)
        result = await self.session.execute(stmt)
        return getattr(result, "rowcount", 0) or 0


__all__ = ["Repository", "RecordNotFound"]

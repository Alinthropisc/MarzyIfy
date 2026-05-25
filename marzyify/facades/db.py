"""`DB` facade — convenient access to the database and request session."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from marzyify.database.engine import Database
from marzyify.facades.facade import Facade


class DB(Facade):
    """`await DB.session()` for the request session, `DB.fresh()` for new one."""

    accessor = Database

    @classmethod
    async def session(cls) -> AsyncSession:
        """Return the session bound to the current request scope."""
        container = await cls._resolve_container()
        return await container.get(AsyncSession)

    @classmethod
    async def _resolve_container(cls):
        from marzyify.facades.facade import _active_container

        container = _active_container.get()
        if container is None:
            raise RuntimeError("DB: no active container in this context.")
        return container

    @classmethod
    @asynccontextmanager
    async def fresh(cls) -> AsyncIterator[AsyncSession]:
        """Open a standalone session outside any request scope."""
        db: Database = await cls._resolve()
        async with db.session() as session:
            yield session


__all__ = ["DB"]

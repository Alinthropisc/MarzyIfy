"""Dishka providers wiring the whole core together.

`CoreProvider` is the single service provider you register everywhere
(FastAPI / Litestar / Aiogram all consume the same one). It exposes:

* settings objects (APP scope, created once),
* a long-lived :class:`Database` (APP scope),
* a per-request :class:`AsyncSession` (REQUEST scope), opened through the
  database's context manager so connections are released automatically.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from dishka import Provider, Scope, from_context, provide
from sqlalchemy.ext.asyncio import AsyncSession

from marzyify.config.settings import (
    AppSettings,
    DatabaseSettings,
    LogSettings,
)
from marzyify.database.engine import Database


class CoreProvider(Provider):
    """Everything the framework core needs, framework-agnostic."""

    settings = from_context(provides=AppSettings, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def database_settings(self, settings: AppSettings) -> DatabaseSettings:
        return settings.database

    @provide(scope=Scope.APP)
    def log_settings(self, settings: AppSettings) -> LogSettings:
        return settings.log

    @provide(scope=Scope.APP)
    async def database(self, settings: DatabaseSettings) -> AsyncIterator[Database]:
        db = Database(settings)
        yield db
        await db.dispose()

    @provide(scope=Scope.REQUEST)
    async def session(self, db: Database) -> AsyncIterator[AsyncSession]:
        async with db.session() as session:
            yield session


__all__ = ["CoreProvider"]

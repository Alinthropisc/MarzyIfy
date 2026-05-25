"""Async engine + session factory.

`Database` owns the SQLAlchemy `AsyncEngine` and a `sessionmaker`. It is meant
to live for the whole application lifetime (one engine per process) and is the
single object the DI container shares everywhere. SQLite gets a NullPool since
its pool tuning options don't apply.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from marzyify.config.settings import DatabaseDriver, DatabaseSettings


class Database:
    """Holds the engine and hands out sessions via an async context manager."""

    def __init__(self, settings: DatabaseSettings) -> None:
        self._settings = settings
        self._engine = self._build_engine(settings)
        self._sessionmaker = async_sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
            autoflush=False,
        )

    @staticmethod
    def _build_engine(settings: DatabaseSettings) -> AsyncEngine:
        if settings.driver is DatabaseDriver.SQLITE:
            return create_async_engine(
                settings.dsn, echo=settings.echo, poolclass=NullPool
            )
        return create_async_engine(
            settings.dsn,
            echo=settings.echo,
            pool_size=settings.pool_size,
            max_overflow=settings.max_overflow,
            pool_timeout=settings.pool_timeout,
            pool_recycle=settings.pool_recycle,
            pool_pre_ping=settings.pool_pre_ping,
        )

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield a session, committing on success and rolling back on error.

        The session is always closed, so connections return to the pool even
        when the body raises — this is what keeps the pool from leaking.
        """
        session = self._sessionmaker()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncSession]:
        """Like :meth:`session`, but wraps the body in an explicit BEGIN.

        Use for multi-step writes outside a request scope (CLI, jobs). The
        connection is always returned to the pool when the block exits.
        """
        async with self.session() as session, session.begin():
            yield session

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[AsyncConnection]:
        """Acquire a raw Core connection (auto-released to the pool)."""
        async with self._engine.connect() as conn:
            yield conn

    async def dispose(self) -> None:
        """Close the engine and all pooled connections on shutdown."""
        await self._engine.dispose()


__all__ = ["Database"]

"""Alembic environment for MarzyIfy projects.

Runs migrations against the async engine built from your `AppSettings`. Set
`MARZYIFY_METADATA="yourapp.models:metadata"` (or rely on the default
`marzyify.database.base:Base.metadata`) so autogenerate sees your tables.
"""

from __future__ import annotations

import asyncio
import importlib
import os

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.pool import NullPool

config = context.config


def _load_metadata():
    target = os.getenv("MARZYIFY_METADATA", "marzyify.database.base:Base")
    module_path, _, attr = target.partition(":")
    obj = getattr(importlib.import_module(module_path), attr or "Base")
    return getattr(obj, "metadata", obj)


target_metadata = _load_metadata()


def _do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,  # cross-DB ALTER support (SQLite/MSSQL)
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=NullPool,
    )
    async with engine.connect() as connection:
        await connection.run_sync(_do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())

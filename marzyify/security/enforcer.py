"""Builds a Casbin AsyncEnforcer backed by our SQLAlchemy engine.

Policies live in the same database as the rest of the app (one engine, one
connection pool), so RBAC/ABAC rules ship with your normal migrations/seeds.
"""

from __future__ import annotations

import casbin
from casbin_async_sqlalchemy_adapter import Adapter
from sqlalchemy.ext.asyncio import AsyncEngine

from marzyify.security.models import MODELS
from marzyify.security.settings import SecuritySettings


def _build_model(settings: SecuritySettings) -> casbin.Model:
    text = settings.model_text or MODELS[settings.model]
    model = casbin.Model()
    model.load_model_from_text(text)
    return model


async def build_enforcer(
    engine: AsyncEngine,
    settings: SecuritySettings | None = None,
) -> casbin.AsyncEnforcer:
    """Create and load an enforcer; creates the policy table if configured."""
    settings = settings or SecuritySettings()
    adapter = Adapter(engine)
    if settings.auto_create_tables:
        await adapter.create_table()

    enforcer = casbin.AsyncEnforcer(_build_model(settings), adapter)
    await enforcer.load_policy()
    return enforcer


__all__ = ["build_enforcer"]

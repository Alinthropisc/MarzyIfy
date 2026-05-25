"""Dishka provider exposing the Casbin enforcer (APP scope, built once)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import casbin
from dishka import Provider, Scope, provide

from marzyify.database.engine import Database
from marzyify.security.enforcer import build_enforcer
from marzyify.security.settings import SecuritySettings


class SecurityProvider(Provider):
    @provide(scope=Scope.APP)
    def security_settings(self) -> SecuritySettings:
        return SecuritySettings()

    @provide(scope=Scope.APP)
    async def enforcer(
        self, db: Database, settings: SecuritySettings
    ) -> AsyncIterator[casbin.AsyncEnforcer]:
        yield await build_enforcer(db.engine, settings)


__all__ = ["SecurityProvider"]

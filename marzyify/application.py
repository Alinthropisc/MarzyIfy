"""The MarzyIfy application — one bootstrap for every framework.

`Application` builds the Dishka container from `CoreProvider` (plus any extra
providers and the chosen framework integration's provider), configures logging,
and exposes `.attach(app)` to wire that container into a FastAPI / Litestar /
aiogram app. Think of it as Laravel's kernel: created once, shared everywhere.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dishka import AsyncContainer, Provider, make_async_container

from marzyify.config.settings import AppSettings
from marzyify.container.providers import CoreProvider
from marzyify.logging.setup import configure_logging

if TYPE_CHECKING:
    from marzyify.integrations.base import Integration


class Application[AppT]:
    def __init__(
        self,
        settings: AppSettings | None = None,
        *,
        providers: list[Provider] | None = None,
        integration: Integration[AppT] | None = None,
    ) -> None:
        self.settings = settings or AppSettings()
        configure_logging(self.settings.log)
        self._integration = integration

        all_providers: list[Provider] = [CoreProvider(), *(providers or [])]
        if integration is not None:
            all_providers.append(integration.dishka_provider())
        self.container: AsyncContainer = make_async_container(
            *all_providers,
            context={AppSettings: self.settings},
        )

    def attach(self, app: AppT) -> AppT:
        """Wire the container into a framework app (FastAPI/Litestar/aiogram)."""
        if self._integration is None:
            raise RuntimeError(
                "Application was created without an integration; pass "
                "`integration=...` to attach a framework app."
            )
        return self._integration.setup(app, self.container)

    async def aclose(self) -> None:
        """Tear down the container (disposes the DB engine, etc.)."""
        await self.container.close()

    async def __aenter__(self) -> Application:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()


__all__ = ["Application"]

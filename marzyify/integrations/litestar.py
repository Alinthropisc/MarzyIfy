"""Litestar integration via the official Dishka setup."""

from __future__ import annotations

from dishka import AsyncContainer, Provider
from dishka.integrations.litestar import LitestarProvider, setup_dishka
from litestar import Litestar

from marzyify.integrations.base import Integration


class LitestarIntegration(Integration[Litestar]):
    def dishka_provider(self) -> Provider:
        return LitestarProvider()

    def setup(self, app: Litestar, container: AsyncContainer) -> Litestar:
        setup_dishka(container, app)
        return app


__all__ = ["LitestarIntegration"]

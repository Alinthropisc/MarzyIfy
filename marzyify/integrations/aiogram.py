"""Aiogram integration via the official Dishka setup."""

from __future__ import annotations

from aiogram import Dispatcher
from dishka import AsyncContainer, Provider
from dishka.integrations.aiogram import AiogramProvider, setup_dishka

from marzyify.integrations.base import Integration


class AiogramIntegration(Integration[Dispatcher]):
    def dishka_provider(self) -> Provider:
        return AiogramProvider()

    def setup(self, app: Dispatcher, container: AsyncContainer) -> Dispatcher:
        setup_dishka(container, app, auto_inject=True)
        return app


__all__ = ["AiogramIntegration"]

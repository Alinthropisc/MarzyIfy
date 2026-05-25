"""Unified integration contract for every supported framework.

Each framework needs two things from us:

1. its own Dishka provider merged into the container (so request-scoped
   framework objects like `Request` / `TelegramObject` resolve), and
2. a framework-specific `setup_dishka(...)` wiring plus, optionally, binding
   the active container so MarzyIfy facades work inside handlers.

`Integration` captures both behind one interface, so `Application.attach(app)`
looks identical no matter which framework you use.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from dishka import AsyncContainer, Provider


class Integration[AppT](ABC):
    """Adapter between the MarzyIfy container and a concrete framework app."""

    @abstractmethod
    def dishka_provider(self) -> Provider:
        """The framework's own Dishka provider, merged into the container."""

    @abstractmethod
    def setup(self, app: AppT, container: AsyncContainer) -> AppT:
        """Wire `container` into `app` and return the app."""


__all__ = ["Integration"]

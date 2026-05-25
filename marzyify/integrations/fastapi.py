"""FastAPI integration."""

from __future__ import annotations

from dishka import AsyncContainer, Provider
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

from marzyify.facades.facade import set_active_container
from marzyify.integrations.base import Integration


class _FacadeMiddleware(BaseHTTPMiddleware):
    """Bind the per-request container so facades resolve inside handlers."""

    async def dispatch(self, request: Request, call_next):
        set_active_container(request.state.dishka_container)
        try:
            return await call_next(request)
        finally:
            set_active_container(None)


class FastAPIIntegration(Integration[FastAPI]):
    def dishka_provider(self) -> Provider:
        return FastapiProvider()

    def setup(self, app: FastAPI, container: AsyncContainer) -> FastAPI:
        # Add the facade middleware first so it sits *inside* Dishka's request
        # middleware (Starlette runs the last-added middleware outermost).
        app.add_middleware(_FacadeMiddleware)
        setup_dishka(container, app)
        return app


__all__ = ["FastAPIIntegration"]

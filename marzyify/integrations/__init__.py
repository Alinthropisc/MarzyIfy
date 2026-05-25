"""Framework integrations. Each import is optional — install the matching
extra (`marzyify[fastapi]`, `[litestar]`, `[aiogram]`) to use it.

All integrations implement the same :class:`Integration` contract, so the app
side always looks the same::

    app = Application(integration=FastAPIIntegration()).attach(my_app)
"""

from marzyify.integrations.base import Integration

__all__ = [
    "Integration",
    "FastAPIIntegration",
    "LitestarIntegration",
    "AiogramIntegration",
]


def __getattr__(name: str):  # lazy, so missing extras don't break imports
    if name == "FastAPIIntegration":
        from marzyify.integrations.fastapi import FastAPIIntegration

        return FastAPIIntegration
    if name == "LitestarIntegration":
        from marzyify.integrations.litestar import LitestarIntegration

        return LitestarIntegration
    if name == "AiogramIntegration":
        from marzyify.integrations.aiogram import AiogramIntegration

        return AiogramIntegration
    raise AttributeError(name)

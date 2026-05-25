"""Laravel-style facades over the Dishka container.

A facade is sugar: instead of declaring `FromDishka[AsyncSession]` you call
`await DB.session()` and the active container resolves the real object. The
"active container" is held in a contextvar that the framework integrations
(or :func:`use_container`) populate per request.

Facades are optional — honest DI via `FromDishka[...]` works in parallel.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import ClassVar

from dishka import AsyncContainer

_active_container: ContextVar[AsyncContainer | None] = ContextVar(
    "marzyify_active_container", default=None
)


def set_active_container(container: AsyncContainer | None) -> None:
    """Bind the container that facades resolve from in the current context."""
    _active_container.set(container)


@asynccontextmanager
async def use_container(container: AsyncContainer) -> AsyncIterator[AsyncContainer]:
    """Temporarily make `container` the active one (e.g. in scripts/tests)."""
    token = _active_container.set(container)
    try:
        yield container
    finally:
        _active_container.reset(token)


class Facade:
    """Base facade. Subclasses set `accessor` to the type they resolve."""

    accessor: ClassVar[type]

    @classmethod
    async def _resolve(cls):
        container = _active_container.get()
        if container is None:
            raise RuntimeError(
                f"{cls.__name__}: no active container. Did the integration "
                "set up the request scope, or wrap calls in `use_container(...)`?"
            )
        return await container.get(cls.accessor)


__all__ = ["Facade", "set_active_container", "use_container"]

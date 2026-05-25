"""Fast event-loop selection that adapts to the host OS.

`Platform.install()` swaps in uvloop (Linux/macOS) or winloop (Windows) when
available, falling back silently to the stdlib asyncio loop otherwise. Call it
once at process start, or use `Platform.run(coro)` instead of `asyncio.run`.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Coroutine
from typing import Any, TypeVar

from loguru import logger

_T = TypeVar("_T")


class Platform:
    """Picks the fastest available event loop for the current platform."""

    _installed = False

    @staticmethod
    def is_windows() -> bool:
        return sys.platform == "win32"

    @classmethod
    def loop_factory(cls):
        """Return the best event-loop policy/runner module, or None."""
        try:
            if cls.is_windows():
                import winloop  # ty: ignore[unresolved-import]

                return winloop
            import uvloop  # ty: ignore[unresolved-import]

            return uvloop
        except ImportError:
            return None

    @classmethod
    def install(cls) -> bool:
        """Install the accelerated loop policy. Returns True if applied."""
        if cls._installed:
            return True
        impl = cls.loop_factory()
        if impl is None:
            logger.debug("Platform: no uvloop/winloop installed, using asyncio.")
            return False
        impl.install()
        cls._installed = True
        logger.debug("Platform: installed {} event loop.", impl.__name__)
        return True

    @classmethod
    def run(cls, coro: Coroutine[Any, Any, _T]) -> _T:
        """Run `coro` on the accelerated loop (like a fast `asyncio.run`)."""
        cls.install()
        return asyncio.run(coro)


__all__ = ["Platform"]

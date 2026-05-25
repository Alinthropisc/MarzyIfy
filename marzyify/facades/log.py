"""`Log` facade — thin static proxy over the loguru logger."""

from __future__ import annotations

from loguru import logger


class Log:
    """`Log.info(...)`, `Log.error(...)` etc. No container needed."""

    @staticmethod
    def __getattr__(name: str):  # pragma: no cover - delegation
        return getattr(logger, name)

    debug = staticmethod(logger.debug)
    info = staticmethod(logger.info)
    warning = staticmethod(logger.warning)
    error = staticmethod(logger.error)
    exception = staticmethod(logger.exception)
    critical = staticmethod(logger.critical)
    bind = staticmethod(logger.bind)


__all__ = ["Log"]

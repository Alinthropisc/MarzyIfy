"""Loguru configuration and stdlib-logging interception."""

from __future__ import annotations

import logging
import sys

from loguru import logger

from marzyify.config.settings import LogSettings


class InterceptHandler(logging.Handler):
    """Redirect stdlib `logging` records into loguru."""

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D102
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def configure_logging(settings: LogSettings) -> None:
    """Apply loguru sinks based on settings. Idempotent — safe to recall."""
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.level,
        serialize=settings.serialize,
        backtrace=True,
        diagnose=False,
    )

    if settings.intercept_std:
        logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)


__all__ = ["configure_logging", "InterceptHandler", "logger"]

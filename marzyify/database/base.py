"""Declarative base for all ORM models in a MarzyIfy app."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Shared declarative base. Import and subclass for your models."""


class TimestampMixin:
    """Adds `created_at` / `updated_at` columns maintained by the DB."""

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


__all__ = ["Base", "TimestampMixin"]

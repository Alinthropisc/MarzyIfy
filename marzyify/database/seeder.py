"""Database seeders — populate tables with initial/fake data.

Subclass :class:`Seeder` and implement `run`. `DatabaseSeeder` is the
conventional entrypoint that calls other seeders; `marzyify db seed` discovers
and runs a seeder class (default `seeders.DatabaseSeeder`).
"""

from __future__ import annotations

import importlib
from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession


class Seeder(ABC):
    @abstractmethod
    async def run(self, session: AsyncSession) -> None:
        """Insert records using `session`."""

    async def call(self, seeder: type[Seeder], session: AsyncSession) -> None:
        """Run another seeder from within this one."""
        await seeder().run(session)


def load_seeder(target: str) -> type[Seeder]:
    """Import a seeder class from a "module:Class" string."""
    module_path, _, attr = target.partition(":")
    cls = getattr(importlib.import_module(module_path), attr or "DatabaseSeeder")
    if not (isinstance(cls, type) and issubclass(cls, Seeder)):
        raise TypeError(f"{target} is not a Seeder subclass")
    return cls


__all__ = ["Seeder", "load_seeder"]

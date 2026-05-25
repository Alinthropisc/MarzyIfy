"""Laravel-style model factories for tests and seeding.

Subclass :class:`Factory`, point `model` at an ORM class, and return column
values from `definition()`. `make()` builds unsaved instances; `create()`
persists them through an :class:`AsyncSession`.

    class UserFactory(Factory[User]):
        model = User

        def definition(self) -> dict:
            return {"email": self.faker.email(), "name": self.faker.name()}

    await UserFactory().create_many(session, 10)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class Factory[ModelT](ABC):
    model: type[ModelT]

    def __init__(self, *, seed: int | None = None) -> None:
        from faker import Faker

        self.faker = Faker()
        if seed is not None:
            Faker.seed(seed)

    @abstractmethod
    def definition(self) -> dict[str, Any]:
        """Return a dict of attribute values for one instance."""

    def make(self, **overrides: Any) -> ModelT:
        """Build a single, unpersisted instance."""
        return self.model(**{**self.definition(), **overrides})

    def make_many(self, count: int, **overrides: Any) -> list[ModelT]:
        return [self.make(**overrides) for _ in range(count)]

    async def create(self, session: AsyncSession, **overrides: Any) -> ModelT:
        """Persist a single instance (flushed, not committed)."""
        instance = self.make(**overrides)
        session.add(instance)
        await session.flush()
        return instance

    async def create_many(
        self, session: AsyncSession, count: int, **overrides: Any
    ) -> list[ModelT]:
        instances = self.make_many(count, **overrides)
        session.add_all(instances)
        await session.flush()
        return instances


__all__ = ["Factory"]

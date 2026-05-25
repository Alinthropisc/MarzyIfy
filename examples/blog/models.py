"""Blog domain models."""

from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column

from marzyify.database.base import Base, TimestampMixin


class Post(Base, TimestampMixin):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    author: Mapped[str] = mapped_column(index=True)
    title: Mapped[str] = mapped_column()
    body: Mapped[str] = mapped_column()
    published: Mapped[bool] = mapped_column(default=False)

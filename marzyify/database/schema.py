"""Laravel-style fluent schema builder on top of Alembic operations.

Use inside a migration's `upgrade()` / `downgrade()`. Because it emits plain
SQLAlchemy types through Alembic, the same migration runs on PostgreSQL, MySQL,
MSSQL and SQLite without changes::

    def upgrade():
        def build(t: Blueprint):
            t.id()
            t.string("email", unique=True)
            t.boolean("active", default=True)
            t.timestamps()
        Schema.create("users", build)
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import sqlalchemy as sa
from alembic import op


class Blueprint:
    """Collects column definitions for a table."""

    def __init__(self, table: str) -> None:
        self.table = table
        self.columns: list[sa.Column] = []

    def _add(self, name: str, *args: Any, **kw: Any) -> Blueprint:
        self.columns.append(sa.Column(name, *args, **kw))
        return self

    # --- common column helpers -------------------------------------------
    def id(self, name: str = "id") -> Blueprint:
        return self._add(name, sa.Integer, primary_key=True, autoincrement=True)

    def big_id(self, name: str = "id") -> Blueprint:
        return self._add(name, sa.BigInteger, primary_key=True, autoincrement=True)

    def string(self, name: str, length: int = 255, **kw) -> Blueprint:
        return self._add(name, sa.String(length), **kw)

    def text(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.Text, **kw)

    def integer(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.Integer, **kw)

    def big_integer(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.BigInteger, **kw)

    def boolean(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.Boolean, **kw)

    def float(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.Float, **kw)

    def numeric(self, name: str, precision=None, scale=None, **kw) -> Blueprint:
        return self._add(name, sa.Numeric(precision, scale), **kw)

    def datetime(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.DateTime(timezone=True), **kw)

    def json(self, name: str, **kw) -> Blueprint:
        return self._add(name, sa.JSON, **kw)

    def foreign_id(self, name: str, references: str, **kw) -> Blueprint:
        """Add an integer FK column, e.g. foreign_id("user_id", "users.id")."""
        return self._add(name, sa.Integer, sa.ForeignKey(references), **kw)

    def timestamps(self) -> Blueprint:
        self._add(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        )
        self._add(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        )
        return self


class Schema:
    """Static facade mirroring Laravel's `Schema::`."""

    @staticmethod
    def create(table: str, callback: Callable[[Blueprint], None]) -> None:
        bp = Blueprint(table)
        callback(bp)
        op.create_table(table, *bp.columns)

    @staticmethod
    def drop(table: str) -> None:
        op.drop_table(table)

    @staticmethod
    def drop_if_exists(table: str) -> None:
        op.execute(sa.text(f"DROP TABLE IF EXISTS {table}"))

    @staticmethod
    def rename(old: str, new: str) -> None:
        op.rename_table(old, new)


__all__ = ["Schema", "Blueprint"]

"""`marzyify craft ...` — code generators (the artisan `make:` equivalent).

    marzyify craft model Post -mfs

generates the model plus (optionally) a migration (-m), a factory (-f) and a
seeder (-s). Combined flags like `-mfs` work just like artisan.
"""

from __future__ import annotations

import re
from pathlib import Path

import typer

from marzyify.cli import db as db_cli

craft_app = typer.Typer(help="Code generators (model / factory / seeder).")


def _snake(name: str) -> str:
    s = re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()
    return re.sub(r"[^a-z0-9_]", "_", s)


def _studly(name: str) -> str:
    return "".join(part.capitalize() for part in _snake(name).split("_"))


def _plural(snake: str) -> str:
    if snake.endswith("y") and snake[-2:-1] not in "aeiou":
        return snake[:-1] + "ies"
    if snake.endswith(("s", "x", "z", "ch", "sh")):
        return snake + "es"
    return snake + "s"


def _write(path: Path, content: str) -> bool:
    if path.exists():
        typer.echo(f"  skip   {path} (exists)")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    (path.parent / "__init__.py").touch(exist_ok=True)
    path.write_text(content)
    typer.echo(f"  create {path}")
    return True


def _model_src(cls: str, table: str) -> str:
    return f'''from sqlalchemy.orm import Mapped, mapped_column

from marzyify.database.base import Base, TimestampMixin


class {cls}(Base, TimestampMixin):
    __tablename__ = "{table}"

    id: Mapped[int] = mapped_column(primary_key=True)
    # TODO: add columns
'''


def _factory_src(cls: str, snake: str) -> str:
    return f"""from marzyify.database.factory import Factory

from models.{snake} import {cls}


class {cls}Factory(Factory[{cls}]):
    model = {cls}

    def definition(self) -> dict:
        return {{
            # "name": self.faker.name(),
        }}
"""


def _seeder_src(cls: str, snake: str) -> str:
    return f"""from sqlalchemy.ext.asyncio import AsyncSession

from marzyify.database.seeder import Seeder

from factories.{snake}_factory import {cls}Factory


class {cls}Seeder(Seeder):
    async def run(self, session: AsyncSession) -> None:
        await {cls}Factory().create_many(session, 10)
"""


@craft_app.command("model")
def model(
    name: str = typer.Argument(..., help="Model class name, e.g. Post."),
    migration: bool = typer.Option(False, "-m", help="Also create a migration."),
    factory: bool = typer.Option(False, "-f", help="Also create a factory."),
    seed: bool = typer.Option(False, "-s", help="Also create a seeder."),
) -> None:
    """Generate a model (and optionally migration / factory / seeder)."""
    cls = _studly(name)
    snake = _snake(name)
    table = _plural(snake)

    typer.echo(f"Crafting {cls} (table: {table})")
    _write(Path("models") / f"{snake}.py", _model_src(cls, table))
    if factory:
        _write(Path("factories") / f"{snake}_factory.py", _factory_src(cls, snake))
    if seed:
        _write(Path("seeders") / f"{snake}_seeder.py", _seeder_src(cls, snake))
    if migration:
        db_cli.makemigrations(message=f"create {table}", autogenerate=True)


__all__ = ["craft_app"]

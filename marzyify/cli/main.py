"""MarzyIfy CLI entry point (`marzyify ...`)."""

from __future__ import annotations

import typer

from marzyify import __version__
from marzyify.cli.craft import craft_app
from marzyify.cli.db import db_app

app = typer.Typer(
    help="MarzyIfy — async batteries for FastAPI, Litestar and Aiogram.",
    no_args_is_help=True,
)
app.add_typer(db_app, name="db")
app.add_typer(craft_app, name="craft")


@app.command()
def version() -> None:
    """Print the installed MarzyIfy version."""
    typer.echo(f"MarzyIfy {__version__}")


if __name__ == "__main__":
    app()

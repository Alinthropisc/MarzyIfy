"""Alembic glue so one set of models/migrations works on every backend.

We don't ship an `alembic.ini`. Instead we build an Alembic `Config` at runtime
that points at the project's `migrations/` directory and injects the DSN from
`AppSettings`. `render_as_batch=True` (set in the env template) makes ALTERs
work on SQLite/MSSQL too — that's the "write once, migrate anywhere" piece.
"""

from __future__ import annotations

from pathlib import Path

from alembic.config import Config

from marzyify.config.settings import AppSettings

_TEMPLATES = Path(__file__).parent / "alembic_templates"


def build_alembic_config(
    migrations_dir: Path,
    settings: AppSettings | None = None,
) -> Config:
    """Return an Alembic Config wired to the project migrations + DSN."""
    settings = settings or AppSettings()
    cfg = Config()
    cfg.set_main_option("script_location", str(migrations_dir))
    cfg.set_main_option("sqlalchemy.url", settings.database.dsn)
    # Stash for env.py to import the right metadata target.
    cfg.attributes["app_settings"] = settings
    return cfg


def init_migrations(migrations_dir: Path) -> None:
    """Scaffold a `migrations/` dir from MarzyIfy templates (idempotent)."""
    versions = migrations_dir / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    for name in ("env.py", "script.py.mako"):
        target = migrations_dir / name
        if not target.exists():
            target.write_text((_TEMPLATES / name).read_text())


__all__ = ["build_alembic_config", "init_migrations"]

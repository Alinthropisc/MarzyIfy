"""Application configuration powered by pydantic-settings.

All settings are read from environment variables / `.env` and validated.
The :class:`DatabaseSettings` block is dialect-agnostic: it builds the right
async SQLAlchemy DSN for postgres / mysql / mssql / sqlite from one schema.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field, SecretStr, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseDriver(StrEnum):
    """Supported database backends and their async SQLAlchemy dialects."""

    POSTGRES = "postgresql+asyncpg"
    MYSQL = "mysql+aiomysql"
    MSSQL = "mssql+aioodbc"
    SQLITE = "sqlite+aiosqlite"


class DatabaseSettings(BaseSettings):
    """Connection + pool configuration for a single database."""

    model_config = SettingsConfigDict(env_prefix="DB_", extra="ignore")

    driver: DatabaseDriver = DatabaseDriver.POSTGRES
    host: str = "localhost"
    port: int | None = None
    user: str = "postgres"
    password: SecretStr = SecretStr("")
    name: str = "marzyify"

    # Pool tuning — guards against connection exhaustion.
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 1800
    pool_pre_ping: bool = True
    echo: bool = False

    _DEFAULT_PORTS = {
        DatabaseDriver.POSTGRES: 5432,
        DatabaseDriver.MYSQL: 3306,
        DatabaseDriver.MSSQL: 1433,
    }

    @computed_field  # type: ignore[prop-decorator]
    @property
    def dsn(self) -> str:
        """Render an async SQLAlchemy connection URL for the chosen driver."""
        if self.driver is DatabaseDriver.SQLITE:
            return f"{self.driver.value}:///{self.name}"

        port = self.port or self._DEFAULT_PORTS[self.driver]
        password = self.password.get_secret_value()
        return (
            f"{self.driver.value}://{self.user}:{password}"
            f"@{self.host}:{port}/{self.name}"
        )


class LogSettings(BaseSettings):
    """Loguru-facing logging options."""

    model_config = SettingsConfigDict(env_prefix="LOG_", extra="ignore")

    level: str = "INFO"
    serialize: bool = False  # emit JSON logs
    intercept_std: bool = True  # route stdlib logging through loguru


class AppSettings(BaseSettings):
    """Root settings object — the single source of truth for the app."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    name: str = "MarzyIfy"
    debug: bool = False
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    log: LogSettings = Field(default_factory=LogSettings)


__all__ = ["AppSettings", "DatabaseSettings", "LogSettings", "DatabaseDriver"]

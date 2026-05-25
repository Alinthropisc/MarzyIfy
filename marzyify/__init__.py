"""MarzyIfy — powerful async batteries for FastAPI, Litestar and Aiogram."""

from marzyify.application import Application
from marzyify.config.settings import (
    AppSettings,
    DatabaseDriver,
    DatabaseSettings,
    LogSettings,
)
from marzyify.container.providers import CoreProvider
from marzyify.database.base import Base, TimestampMixin
from marzyify.database.engine import Database
from marzyify.database.factory import Factory
from marzyify.database.repository import RecordNotFound, Repository
from marzyify.database.schema import Blueprint, Schema
from marzyify.database.seeder import Seeder
from marzyify.database.service import Service
from marzyify.facades import DB, Log, use_container
from marzyify.runtime import Platform

__version__ = "0.1.0"

__all__ = [
    "Application",
    "AppSettings",
    "DatabaseSettings",
    "LogSettings",
    "DatabaseDriver",
    "CoreProvider",
    "Base",
    "TimestampMixin",
    "Database",
    "Factory",
    "Seeder",
    "Schema",
    "Blueprint",
    "Repository",
    "RecordNotFound",
    "Service",
    "Platform",
    "DB",
    "Log",
    "use_container",
]

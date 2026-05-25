"""Settings for the security (Casbin) module."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class SecuritySettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SECURITY_", extra="ignore")

    # Built-in model: "rbac" | "abac". Ignored if `model_text` is set.
    model: str = "rbac"
    # Inline Casbin model definition; overrides `model` when provided.
    model_text: str | None = None
    # Create the casbin policy table on startup.
    auto_create_tables: bool = True


__all__ = ["SecuritySettings"]

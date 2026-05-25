"""Tests for the aiogram blog example.

Aiogram can't be driven over HTTP like FastAPI/Litestar, so we test the shared
service layer against a real database + enforcer, and assert the integration
attaches to a Dispatcher and resolves dependencies.
"""

import casbin
import pytest
from aiogram import Dispatcher, Router

from marzyify import Application, AppSettings
from marzyify.config.settings import DatabaseDriver, DatabaseSettings, LogSettings
from marzyify.database.base import Base
from marzyify.security import SecurityProvider


@pytest.fixture
async def app(tmp_path):
    settings = AppSettings(
        database=DatabaseSettings(
            driver=DatabaseDriver.SQLITE, name=str(tmp_path / "bot.db")
        ),
        log=LogSettings(level="WARNING", intercept_std=False),
    )
    from examples.blog.policies import register as register_domain
    from examples.blog_aiogram import app as bot_app  # noqa: F401  (import side wiring)

    register_domain()
    application = Application(settings, providers=[SecurityProvider()])
    db = await application.container.get(__import__("marzyify").Database)
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    enforcer = await application.container.get(casbin.AsyncEnforcer)
    await enforcer.add_policy("author", "posts", "create")
    await enforcer.add_role_for_user("alice", "author")
    yield application
    await application.aclose()


async def test_service_create_respects_rbac(app):
    from examples.blog_aiogram import service

    db = await app.container.get(__import__("marzyify").Database)
    enforcer = await app.container.get(casbin.AsyncEnforcer)

    async with db.session() as session:
        post = await service.create_post(
            session, enforcer, "alice", "  Hello  ", "body"
        )
        assert post.title == "Hello"  # observer trimmed it

        with pytest.raises(service.NotAllowed):
            await service.create_post(session, enforcer, "intruder", "x", "y")


async def test_service_update_enforces_policy(app):
    from examples.blog_aiogram import service

    db = await app.container.get(__import__("marzyify").Database)
    enforcer = await app.container.get(casbin.AsyncEnforcer)

    async with db.session() as session:
        post = await service.create_post(session, enforcer, "alice", "t", "b")
        with pytest.raises(service.NotAllowed):
            await service.update_post(session, "bob", post.id, "hacked", "z")


def test_integration_attaches_to_dispatcher(tmp_path):
    settings = AppSettings(
        database=DatabaseSettings(
            driver=DatabaseDriver.SQLITE, name=str(tmp_path / "i.db")
        ),
        log=LogSettings(level="WARNING", intercept_std=False),
    )
    from marzyify.integrations import AiogramIntegration

    application = Application(settings, integration=AiogramIntegration())
    dp = Dispatcher()
    dp.include_router(Router())
    result = application.attach(dp)
    assert result is dp

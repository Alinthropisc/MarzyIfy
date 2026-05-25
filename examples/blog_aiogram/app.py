"""Blog example on **Aiogram** — same domain, as a Telegram bot.

Reuses the models / factory / policy from ``examples.blog`` and the shared
``service`` layer. Handlers receive dependencies through Dishka
(``FromDishka`` with ``auto_inject=True``), with the Telegram username as the
authorization subject.

Run it (needs a bot token)::

    BOT_TOKEN=123:abc uv run --extra all --extra casbin --extra factories \\
        python -m examples.blog_aiogram.app

Commands:
    /posts                 list published posts
    /create <title> | <body>   create a post (requires the "author" role)
"""

from __future__ import annotations

import os

import casbin
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message
from dishka.integrations.aiogram import FromDishka
from sqlalchemy.ext.asyncio import AsyncSession

from examples.blog.factories import PostFactory
from examples.blog.policies import register as register_domain
from examples.blog_aiogram import service
from marzyify import Application, AppSettings, Database, Platform
from marzyify.config.settings import DatabaseDriver, DatabaseSettings, LogSettings
from marzyify.database.base import Base
from marzyify.integrations import AiogramIntegration
from marzyify.security import SecurityProvider

settings = AppSettings(
    database=DatabaseSettings(driver=DatabaseDriver.SQLITE, name="blog_aiogram.db"),
    log=LogSettings(level="INFO", intercept_std=False),
)
register_domain()
application = Application(
    settings, providers=[SecurityProvider()], integration=AiogramIntegration()
)

router = Router()


def _subject(message: Message) -> str:
    return message.from_user.username if message.from_user else "anonymous"


@router.message(Command("posts"))
async def cmd_posts(message: Message, session: FromDishka[AsyncSession]) -> None:
    posts = await service.list_published(session)
    if not posts:
        await message.answer("No posts yet.")
        return
    await message.answer("\n".join(f"#{p.id} {p.title} — @{p.author}" for p in posts))


@router.message(Command("create"))
async def cmd_create(
    message: Message,
    session: FromDishka[AsyncSession],
    enforcer: FromDishka[casbin.AsyncEnforcer],
) -> None:
    payload = (message.text or "").removeprefix("/create").strip()
    title, _, body = payload.partition("|")
    try:
        post = await service.create_post(
            session, enforcer, _subject(message), title.strip(), body.strip()
        )
    except service.NotAllowed as exc:
        await message.answer(f"⛔ {exc}")
        return
    await message.answer(f"✅ Created post #{post.id}")


async def _bootstrap() -> None:
    db = await application.container.get(Database)
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    enforcer = await application.container.get(casbin.AsyncEnforcer)
    await enforcer.add_policy("author", "posts", "create")
    await enforcer.add_role_for_user("alice", "author")
    async with db.session() as session:
        await PostFactory().create_many(session, 3, author="alice")


async def main() -> None:
    await _bootstrap()
    bot = Bot(token=os.environ["BOT_TOKEN"])
    dp = Dispatcher()
    dp.include_router(router)
    application.attach(dp)  # wires Dishka with auto_inject=True
    try:
        await dp.start_polling(bot)
    finally:
        await application.aclose()
        await bot.session.close()


if __name__ == "__main__":
    Platform.run(main())

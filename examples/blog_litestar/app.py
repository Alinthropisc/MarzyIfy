"""Blog example on **Litestar** — same domain, different framework.

Reuses the models / factory / policy / observer from ``examples.blog`` to show
that one set of MarzyIfy domain code runs unchanged under another framework.
Litestar handlers use honest DI (``FromDishka`` + ``@inject``) rather than the
facades, demonstrating the co-equal injection path.

Run it::

    uv run --extra all --extra casbin --extra factories \\
        litestar --app examples.blog_litestar.app:app run --reload
"""

from __future__ import annotations

from typing import Annotated

import casbin
from dishka import FromDishka
from dishka.integrations.litestar import inject
from litestar import Litestar, get, patch, post
from litestar.exceptions import NotAuthorizedException, NotFoundException
from litestar.params import Parameter
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from examples.blog.factories import PostFactory
from examples.blog.models import Post
from examples.blog.policies import register as register_domain
from marzyify import Application, AppSettings, Database
from marzyify.config.settings import DatabaseDriver, DatabaseSettings, LogSettings
from marzyify.database.base import Base
from marzyify.integrations import LitestarIntegration
from marzyify.security import SecurityProvider
from marzyify.security.policy import PolicyRegistry, run_ability

# --- bootstrap -------------------------------------------------------------
settings = AppSettings(
    database=DatabaseSettings(driver=DatabaseDriver.SQLITE, name="blog_litestar.db"),
    log=LogSettings(level="WARNING", intercept_std=False),
)
register_domain()  # wire Post policy + observer (shared with the FastAPI example)
application = Application(
    settings, providers=[SecurityProvider()], integration=LitestarIntegration()
)

UserHeader = Annotated[str, Parameter(header="X-User")]


class PostIn(BaseModel):
    title: str
    body: str


class PostOut(BaseModel):
    id: int
    author: str
    title: str
    published: bool

    model_config = {"from_attributes": True}


@get("/posts")
@inject
async def list_posts(session: FromDishka[AsyncSession]) -> list[PostOut]:
    result = await session.execute(select(Post).where(Post.published.is_(True)))
    return [PostOut.model_validate(p) for p in result.scalars()]


@post("/posts", status_code=201)
@inject
async def create_post(
    data: PostIn,
    session: FromDishka[AsyncSession],
    enforcer: FromDishka[casbin.AsyncEnforcer],
    x_user: UserHeader,
) -> PostOut:
    if not enforcer.enforce(x_user, "posts", "create"):  # Casbin RBAC
        raise NotAuthorizedException("Not allowed to create posts")
    post = Post(author=x_user, title=data.title, body=data.body, published=True)
    session.add(post)
    await session.flush()
    return PostOut.model_validate(post)


@patch("/posts/{post_id:int}")
@inject
async def update_post(
    post_id: int,
    data: PostIn,
    session: FromDishka[AsyncSession],
    x_user: UserHeader,
) -> PostOut:
    post = await session.get(Post, post_id)
    if post is None:
        raise NotFoundException("Post not found")
    # Policy-based authorization (same PostPolicy as the FastAPI example).
    policy = PolicyRegistry.policy_for(post)
    if not await run_ability(policy, "update", x_user, post):
        raise NotAuthorizedException("You can only edit your own posts")
    post.title, post.body = data.title, data.body
    return PostOut.model_validate(post)


async def _on_startup(_app: Litestar) -> None:
    db = await application.container.get(Database)
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    enforcer = await application.container.get(casbin.AsyncEnforcer)
    await enforcer.add_policy("author", "posts", "create")
    await enforcer.add_role_for_user("alice", "author")
    async with db.session() as session:
        await PostFactory().create_many(session, 3, author="alice")


async def _on_shutdown(_app: Litestar) -> None:
    await application.aclose()


app = Litestar(
    route_handlers=[list_posts, create_post, update_post],
    on_startup=[_on_startup],
    on_shutdown=[_on_shutdown],
)
application.attach(app)

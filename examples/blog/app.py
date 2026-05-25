"""Blog example — the whole MarzyIfy stack on FastAPI.

Run it::

    uv run --extra all --extra casbin --extra factories \\
        uvicorn examples.blog.app:app --reload

Demonstrates: single `Application` bootstrap, DI session via `FromDishka`,
Casbin RBAC with `@requires`, model Policy via `Gate.can`, model Observer,
and a factory-driven seed on startup. Uses SQLite so it runs with no setup.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import casbin
from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, FastAPI, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marzyify import Application, AppSettings, Database
from marzyify.config.settings import DatabaseDriver, DatabaseSettings, LogSettings
from marzyify.database.base import Base
from marzyify.integrations import FastAPIIntegration
from marzyify.security import (
    Gate,
    PermissionDenied,
    SecurityProvider,
    requires,
    set_current_subject,
)

from .factories import PostFactory
from .models import Post
from .policies import register as register_domain

# --- bootstrap -------------------------------------------------------------
settings = AppSettings(
    database=DatabaseSettings(driver=DatabaseDriver.SQLITE, name="blog.db"),
    log=LogSettings(level="WARNING", intercept_std=False),
)
register_domain()  # wire Post policy + observer
application = Application(
    settings, providers=[SecurityProvider()], integration=FastAPIIntegration()
)


class PostIn(BaseModel):
    title: str
    body: str


class PostOut(BaseModel):
    id: int
    author: str
    title: str
    published: bool


router = APIRouter(route_class=DishkaRoute)


@router.get("/posts", response_model=list[PostOut])
async def list_posts(session: FromDishka[AsyncSession]) -> list[Post]:
    result = await session.execute(select(Post).where(Post.published.is_(True)))
    return list(result.scalars())


@router.post("/posts", response_model=PostOut, status_code=201)
@requires("posts", "create")  # Casbin RBAC check on the current subject
async def create_post(
    data: PostIn,
    session: FromDishka[AsyncSession],
    x_user: str = Header(...),
) -> Post:
    post = Post(author=x_user, title=data.title, body=data.body, published=True)
    session.add(post)
    await session.flush()
    return post


@router.patch("/posts/{post_id}", response_model=PostOut)
async def update_post(
    post_id: int,
    data: PostIn,
    session: FromDishka[AsyncSession],
    x_user: str = Header(...),
) -> Post:
    post = await session.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "Post not found")
    # Policy-based authorization (Laravel `Gate::authorize('update', $post)`).
    if await Gate.cannot("update", post, x_user):
        raise HTTPException(403, "You can only edit your own posts")
    post.title, post.body = data.title, data.body
    return post


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    db = await application.container.get(Database)
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    enforcer = await application.container.get(casbin.AsyncEnforcer)
    await enforcer.add_policy("author", "posts", "create")
    await enforcer.add_role_for_user("alice", "author")
    async with db.session() as session:
        await PostFactory().create_many(session, 3, author="alice")
    yield
    await application.aclose()


app = FastAPI(title="MarzyIfy Blog Example", lifespan=lifespan)
application.attach(app)


@app.middleware("http")
async def bind_subject(request, call_next):
    """Treat the X-User header as the authenticated subject for the demo."""
    set_current_subject(request.headers.get("x-user"))
    return await call_next(request)


@app.exception_handler(PermissionDenied)
async def _denied(_, exc: PermissionDenied):
    raise HTTPException(403, str(exc))


app.include_router(router)

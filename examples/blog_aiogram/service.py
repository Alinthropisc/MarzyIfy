"""Framework-agnostic blog operations shared by the aiogram handlers.

Keeping the domain logic here (instead of inside handlers) means it can be unit
tested without a Telegram connection — and it's the same logic the FastAPI /
Litestar examples express through their routes.
"""

from __future__ import annotations

import casbin
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from examples.blog.models import Post
from marzyify.security.policy import PolicyRegistry, run_ability


class NotAllowed(Exception):
    """Raised when RBAC or a policy denies the action."""


async def list_published(session: AsyncSession) -> list[Post]:
    result = await session.execute(select(Post).where(Post.published.is_(True)))
    return list(result.scalars())


async def create_post(
    session: AsyncSession,
    enforcer: casbin.AsyncEnforcer,
    user: str,
    title: str,
    body: str,
) -> Post:
    if not enforcer.enforce(user, "posts", "create"):  # Casbin RBAC
        raise NotAllowed("You are not allowed to create posts")
    post = Post(author=user, title=title, body=body, published=True)
    session.add(post)
    await session.flush()
    return post


async def update_post(
    session: AsyncSession, user: str, post_id: int, title: str, body: str
) -> Post:
    post = await session.get(Post, post_id)
    if post is None:
        raise NotAllowed("Post not found")
    policy = PolicyRegistry.policy_for(post)  # same PostPolicy as other examples
    if not await run_ability(policy, "update", user, post):
        raise NotAllowed("You can only edit your own posts")
    post.title, post.body = title, body
    return post

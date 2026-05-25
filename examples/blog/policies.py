"""Policy + observer for Post, wired into the registries."""

from __future__ import annotations

from loguru import logger

from marzyify.database.observer import Observer, register_observer
from marzyify.security.policy import Policy, PolicyRegistry

from .models import Post


class PostPolicy(Policy):
    """Authors may edit their own posts; everyone may view published ones."""

    def update(self, subject, post: Post) -> bool:
        return post.author == subject

    def view(self, subject, post: Post) -> bool:
        return post.published or post.author == subject


class PostObserver(Observer):
    def creating(self, post: Post) -> None:
        post.title = post.title.strip()

    def created(self, post: Post) -> None:
        logger.info("Post created by {}: {!r}", post.author, post.title)


_registered = False


def register() -> None:
    """Wire the Post policy + observer once (idempotent across imports)."""
    global _registered
    if _registered:
        return
    PolicyRegistry.register(Post, PostPolicy())
    register_observer(Post, PostObserver())
    _registered = True

"""Optional service-layer base.

A service holds business logic that spans one or more repositories and runs
inside a single session/transaction. Use it when logic outgrows plain CRUD;
for simple cases call a :class:`Repository` directly — no service needed.

    class PostService(Service):
        def __init__(self, session, posts: PostRepository):
            super().__init__(session)
            self.posts = posts

        async def publish(self, post_id: int) -> Post:
            post = await self.posts.get_or_fail(post_id)
            post.published = True
            return post
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class Service:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def flush(self) -> None:
        await self.session.flush()


__all__ = ["Service"]

"""Factories for the blog example."""

from __future__ import annotations

from marzyify.database.factory import Factory

from .models import Post


class PostFactory(Factory[Post]):
    model = Post

    def definition(self) -> dict:
        return {
            "author": self.faker.user_name(),
            "title": self.faker.sentence(nb_words=5),
            "body": self.faker.paragraph(),
            "published": True,
        }

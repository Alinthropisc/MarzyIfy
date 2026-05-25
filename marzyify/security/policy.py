"""Laravel-style policies: per-model authorization classes.

A policy groups ability checks for one model. Methods receive the subject and
(optionally) the resource instance and return a bool (sync or async)::

    class PostPolicy(Policy):
        async def update(self, subject, post) -> bool:
            return post.author_id == subject

    PolicyRegistry.register(Post, PostPolicy())

Then `await Gate.can(subject, "update", post)` consults it. Policies are pure
Python, so a method may also delegate to the Casbin enforcer if you want.
"""

from __future__ import annotations

import inspect
from typing import Any


class Policy:
    """Base class for model policies. Define `ability(subject, resource)` methods."""


class PolicyRegistry:
    _policies: dict[type, Policy] = {}

    @classmethod
    def register(cls, model: type, policy: Policy) -> None:
        cls._policies[model] = policy

    @classmethod
    def policy_for(cls, resource: Any) -> Policy | None:
        model = resource if isinstance(resource, type) else type(resource)
        return cls._policies.get(model)

    @classmethod
    def clear(cls) -> None:
        cls._policies.clear()


async def run_ability(
    policy: Policy, ability: str, subject: Any, resource: Any
) -> bool:
    method = getattr(policy, ability, None)
    if method is None:
        raise AttributeError(f"{type(policy).__name__} has no ability {ability!r}")
    result = method(subject, resource)
    if inspect.isawaitable(result):
        result = await result
    return bool(result)


__all__ = ["Policy", "PolicyRegistry", "run_ability"]

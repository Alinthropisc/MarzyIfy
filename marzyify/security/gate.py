"""`Gate` facade and `@requires` decorator — Laravel-style authorization.

`Gate` resolves the Casbin enforcer from the active container. The current
subject (user id / role) is held in a contextvar that your auth middleware
sets per request; `set_current_subject(...)` / `use_subject(...)` manage it.
"""

from __future__ import annotations

import functools
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Any

import casbin

from marzyify.facades.facade import Facade
from marzyify.security.policy import PolicyRegistry, run_ability

_current_subject: ContextVar[Any] = ContextVar("marzyify_current_subject", default=None)


def set_current_subject(subject: Any) -> None:
    """Bind the subject (user/role) authorization checks run against."""
    _current_subject.set(subject)


@asynccontextmanager
async def use_subject(subject: Any) -> AsyncIterator[Any]:
    token = _current_subject.set(subject)
    try:
        yield subject
    finally:
        _current_subject.reset(token)


class PermissionDenied(Exception):
    """Raised by `@requires` / `Gate.authorize` when access is not allowed."""


class Gate(Facade):
    accessor = casbin.AsyncEnforcer

    @classmethod
    async def allows(cls, sub: Any, obj: str, act: str) -> bool:
        enforcer: casbin.AsyncEnforcer = await cls._resolve()
        return enforcer.enforce(sub, obj, act)

    @classmethod
    async def denies(cls, sub: Any, obj: str, act: str) -> bool:
        return not await cls.allows(sub, obj, act)

    @classmethod
    async def authorize(cls, obj: str, act: str, sub: Any = None) -> None:
        """Raise :class:`PermissionDenied` unless the subject may `act` on `obj`."""
        subject = sub if sub is not None else _current_subject.get()
        if subject is None:
            raise PermissionDenied("No current subject to authorize.")
        if not await cls.allows(subject, obj, act):
            raise PermissionDenied(f"{subject!r} cannot {act} on {obj!r}")

    # --- policy-based authorization (Laravel `Gate::allows('update', $post)`) -
    @classmethod
    async def can(cls, ability: str, resource: Any, sub: Any = None) -> bool:
        """Check `ability` against the policy registered for `resource`."""
        subject = sub if sub is not None else _current_subject.get()
        policy = PolicyRegistry.policy_for(resource)
        if policy is None:
            raise PermissionDenied(f"No policy registered for {resource!r}")
        return await run_ability(policy, ability, subject, resource)

    @classmethod
    async def cannot(cls, ability: str, resource: Any, sub: Any = None) -> bool:
        return not await cls.can(ability, resource, sub)

    @classmethod
    async def authorize_resource(
        cls, ability: str, resource: Any, sub: Any = None
    ) -> None:
        """Raise :class:`PermissionDenied` unless the policy allows `ability`."""
        if not await cls.can(ability, resource, sub):
            raise PermissionDenied(f"Not authorized to {ability} {resource!r}")


def requires(obj: str, act: str) -> Callable[[Callable[..., Awaitable]], Callable]:
    """Decorate an async handler to enforce `obj`/`act` on the current subject."""

    def decorator(func: Callable[..., Awaitable]) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any):
            await Gate.authorize(obj, act)
            return await func(*args, **kwargs)

        return wrapper

    return decorator


__all__ = [
    "Gate",
    "requires",
    "PermissionDenied",
    "set_current_subject",
    "use_subject",
]

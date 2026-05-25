"""Laravel-style model observers backed by SQLAlchemy mapper events.

Define hooks on an :class:`Observer` and register it for a model::

    class UserObserver(Observer):
        def creating(self, user): user.email = user.email.lower()
        def created(self, user): logger.info("user {} created", user.id)

    register_observer(User, UserObserver())

Hooks run synchronously inside the unit of work (flush), so they must not
await. `before_*` hooks may still mutate the instance; `after_*` hooks observe
the persisted state. Supported: creating/created, updating/updated,
deleting/deleted, retrieved (on load).
"""

from __future__ import annotations

from sqlalchemy import event

# Observer method -> (SQLAlchemy event, passes (mapper, connection, target)?)
_EVENT_MAP = {
    "creating": "before_insert",
    "created": "after_insert",
    "updating": "before_update",
    "updated": "after_update",
    "deleting": "before_delete",
    "deleted": "after_delete",
}


class Observer:
    """Base class. Override any of the lifecycle hooks you care about."""

    def creating(self, instance) -> None: ...
    def created(self, instance) -> None: ...
    def updating(self, instance) -> None: ...
    def updated(self, instance) -> None: ...
    def deleting(self, instance) -> None: ...
    def deleted(self, instance) -> None: ...
    def retrieved(self, instance) -> None: ...


def _is_overridden(observer: Observer, name: str) -> bool:
    return getattr(type(observer), name) is not getattr(Observer, name)


def register_observer(model: type, observer: Observer) -> None:
    """Attach an observer's hooks to `model` via SQLAlchemy mapper events."""
    for hook, sa_event in _EVENT_MAP.items():
        if _is_overridden(observer, hook):
            method = getattr(observer, hook)

            def listener(mapper, connection, target, _m=method):
                _m(target)

            event.listen(model, sa_event, listener)

    if _is_overridden(observer, "retrieved"):

        def on_load(target, context, _m=observer.retrieved):
            _m(target)

        event.listen(model, "load", on_load)


def observes(model: type):
    """Class decorator: `@observes(User)` registers the observer instance."""

    def decorator(observer_cls: type[Observer]) -> type[Observer]:
        register_observer(model, observer_cls())
        return observer_cls

    return decorator


__all__ = ["Observer", "register_observer", "observes"]

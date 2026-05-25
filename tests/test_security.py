import pytest

from marzyify import Application, AppSettings
from marzyify.config.settings import DatabaseDriver, DatabaseSettings, LogSettings
from marzyify.facades.facade import use_container
from marzyify.security import Gate, PermissionDenied, SecurityProvider, use_subject


@pytest.fixture
def settings(tmp_path):
    return AppSettings(
        database=DatabaseSettings(
            driver=DatabaseDriver.SQLITE, name=str(tmp_path / "sec.db")
        ),
        log=LogSettings(level="WARNING"),
    )


async def test_gate_allows_after_policy_added(settings):
    app = Application(settings, providers=[SecurityProvider()])
    try:
        async with use_container(app.container):
            enforcer = await app.container.get(__import__("casbin").AsyncEnforcer)
            await enforcer.add_policy("admin", "posts", "edit")
            await enforcer.add_role_for_user("alice", "admin")

            assert await Gate.allows("alice", "posts", "edit") is True
            assert await Gate.denies("bob", "posts", "edit") is True

            async with use_subject("alice"):
                await Gate.authorize("posts", "edit")  # no raise
            with pytest.raises(PermissionDenied):
                async with use_subject("bob"):
                    await Gate.authorize("posts", "edit")
    finally:
        await app.aclose()

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from marzyify.config.settings import DatabaseDriver, DatabaseSettings
from marzyify.database.base import Base
from marzyify.database.engine import Database
from marzyify.database.observer import Observer, register_observer
from marzyify.security.policy import Policy, PolicyRegistry, run_ability


class Doc(Base):
    __tablename__ = "docs"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column()
    title: Mapped[str] = mapped_column()


_events: list[str] = []


class DocObserver(Observer):
    def creating(self, doc):
        doc.title = doc.title.strip()

    def created(self, doc):
        _events.append(f"created:{doc.id}")


register_observer(Doc, DocObserver())


@pytest.fixture
async def db(tmp_path):
    database = Database(
        DatabaseSettings(driver=DatabaseDriver.SQLITE, name=str(tmp_path / "o.db"))
    )
    async with database.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield database
    await database.dispose()


async def test_observer_hooks_fire_on_insert(db):
    _events.clear()
    async with db.session() as session:
        doc = Doc(owner="a", title="  hello  ")
        session.add(doc)
        await session.flush()
        assert doc.title == "hello"  # creating() trimmed it
    assert _events == [f"created:{doc.id}"]  # created() fired


async def test_policy_ability_via_registry():
    class DocPolicy(Policy):
        def update(self, subject, doc) -> bool:
            return doc.owner == subject

    PolicyRegistry.register(Doc, DocPolicy())
    doc = Doc(owner="alice", title="t")
    policy = PolicyRegistry.policy_for(doc)
    assert await run_ability(policy, "update", "alice", doc) is True
    assert await run_ability(policy, "update", "bob", doc) is False
    PolicyRegistry.clear()

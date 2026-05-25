import pytest
from sqlalchemy.orm import Mapped, mapped_column

from marzyify.config.settings import DatabaseDriver, DatabaseSettings
from marzyify.database.base import Base
from marzyify.database.engine import Database
from marzyify.database.repository import RecordNotFound, Repository


class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    active: Mapped[bool] = mapped_column(default=True)


class ItemRepository(Repository[Item]):
    model = Item


@pytest.fixture
async def db(tmp_path):
    database = Database(
        DatabaseSettings(driver=DatabaseDriver.SQLITE, name=str(tmp_path / "r.db"))
    )
    async with database.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield database
    await database.dispose()


async def test_crud_roundtrip(db):
    async with db.session() as session:
        repo = ItemRepository(session)
        a = await repo.create(name="a", active=True)
        await repo.create(name="b", active=False)

        assert await repo.count() == 2
        assert await repo.count(active=True) == 1
        assert await repo.exists(name="a") is True
        assert (await repo.get_or_fail(a.id)).name == "a"
        assert [i.name for i in await repo.find_by(active=False)] == ["b"]

        await repo.delete(a)
        assert await repo.count() == 1


async def test_get_or_fail_raises(db):
    async with db.session() as session:
        with pytest.raises(RecordNotFound):
            await ItemRepository(session).get_or_fail(999)


async def test_transaction_context_manager_persists(db):
    async with db.transaction() as session:
        await ItemRepository(session).create(name="tx")
    async with db.session() as session:
        assert await ItemRepository(session).count(name="tx") == 1

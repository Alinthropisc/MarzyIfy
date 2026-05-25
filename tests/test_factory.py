import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Mapped, mapped_column

from marzyify.config.settings import DatabaseDriver, DatabaseSettings
from marzyify.database.base import Base
from marzyify.database.engine import Database
from marzyify.database.factory import Factory


class Widget(Base):
    __tablename__ = "widgets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()


class WidgetFactory(Factory[Widget]):
    model = Widget

    def definition(self) -> dict:
        return {"name": self.faker.word()}


@pytest.fixture
async def db(tmp_path):
    database = Database(
        DatabaseSettings(driver=DatabaseDriver.SQLITE, name=str(tmp_path / "f.db"))
    )
    async with database.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield database
    await database.dispose()


def test_make_does_not_persist():
    widget = WidgetFactory().make(name="fixed")
    assert widget.name == "fixed"
    assert widget.id is None


async def test_create_many_persists(db):
    async with db.session() as session:
        await WidgetFactory().create_many(session, 5)
    async with db.session() as session:
        count = await session.scalar(select(func.count()).select_from(Widget))
    assert count == 5
